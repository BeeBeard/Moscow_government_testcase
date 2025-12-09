import requests
import dotenv
import re
from typing import Tuple
from loguru import logger
import os
import platform
import json
from datetime import datetime


class ARCEAsearcher:
    """The All-Russian classifier of economic activities"""

    # Указываем headers для корректности запроса на github
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "*/*",
        "Connection": "keep-alive"
    }

    # Подтягиваем ссылку из .env
    filepath = os.path.join("app", "src", "arcea.json")

    def __init__(self):
        self.arcea: dict = {}
        self.normalize_phone = None

    def __update_arcea(self):
        """Обновить файл с данными ОКВЭД"""

        base_url = dotenv.get_key(".env", "BASE_URL")  # Берем ссылку из .env, делаем запрос, сохраняем результат
        response = requests.get(base_url, headers=self.headers)
        response.raise_for_status()

        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(response.json(), f, ensure_ascii=False, indent=4)
        except Exception as e:
            raise ValueError(f"Не удалось обновить файл с данными ОКВЭД")

    def get_arcea(self) -> dict:
        """
        По HTTPS загрузить okved.json из этого репозитория (файл обновляется ежедневно).
        Реализовал сохранение файла если он не сегодняшний
        """

        if not os.path.exists(self.filepath) or not self.__check_date_create():
            self.__update_arcea()

        with open(self.filepath, "r", encoding="utf-8") as f:
            self.arcea = json.load(f)

        if not self.arcea:
            raise ValueError(f"Данные ОКВЭД не найдены")

        return self.arcea

    def __check_date_create(self):
        """Проверяем дату изменения файла"""
        stat = os.stat(self.filepath)
        current_date = datetime.now().date()

        if platform.system() == "Windows":
            if current_date <= datetime.fromtimestamp(stat.st_ctime).date():  # дата создания файла
                return True, "Файл актуальный"
        else:

            try:
                if current_date <= datetime.fromtimestamp(stat.st_birthtime).date():  # macOS
                    return True, "Файл актуальный"

            except AttributeError:
                return True, "Файл не актуальный"

    def get_normalize_phone(self, phone: str) -> Tuple:
        """
        Принять строку, содержащую российский мобильный номер в любом формате (ввод без ограничений).
        Спроектировать общий алгоритм нормализации. Результат — строго +79XXXXXXXXX.
        Если нормализовать нельзя — вернуть false + ошибку.
        :param phone:
        :return: normalize_phone: str, error: str
        """

        number_str = re.sub(r"\D", "", phone)

        if len(number_str) == 11:  # Если количество цифр верное
            if number_str.startswith("8"):
                number_str = "7" + number_str[1:]
            elif not number_str.startswith("7"):
                return False, "Неверный код страны"

        elif len(number_str) == 10:  # Если количество цифр не верное, добавляем код страны
            if number_str.startswith("9"):
                number_str = "7" + number_str
            else:
                return False, "Неверный формат номера"
        else:
            return False, "Неверная длина номера"

        if not number_str.startswith("79"):  # Проверяем, что номер начинается с 79
            return False, "Это не мобильный номер РФ"

        self.normalize_phone = number_str
        return f"+{number_str}", None

    def find_longest_code_match(self):
        """
        Найти код ОКВЭД с максимальным совпадением по окончанию нормализованного номера.
        Если совпадений нет — применить резервную стратегию (на выбор разработчика).
        Проходим по списку, по node, внутри словаря используем рекурсию с nonlocal
        """

        best_match = {}
        best_length = 0
        best_path = []  # путь от корня до найденного элемента
        current_path = []  # для отслеживания текущего пути

        def traverse(node):
            nonlocal best_match, best_length, best_path  # делаем переменным доступными вне функции

            if 'code' in node:
                current_path.append(node)
                code_clean = node.get('code').replace(".", "")

                if code_clean and code_clean in self.normalize_phone:  # полное вхождение подстроки
                    code_length = len(code_clean)
                    if code_length > best_length:  # Если текущая длина больше ранее найденой
                        best_length = code_length
                        best_match = node
                        best_path = current_path.copy()

                        # Если нашли код длиной как вся строка — можно остановиться
                        if code_length >= len(self.normalize_phone):
                            return True

                # Рекурсия в дочерние элементы
                if 'items' in node:
                    for item in node.get('items'):
                        if traverse(item):
                            return True

                current_path.pop()
            return False

        if not self.arcea:
            self.get_arcea()

        for row in self.arcea:
            traverse(row)

        return best_match, best_length, best_path

    def start_find(self, phone: str):
        result, error = self.get_normalize_phone(phone)
        if not result:
            logger.info(error)
            return

        best_match, best_length, best_path = self.find_longest_code_match()
        logger.info(
            f"Результат:\n"
            f"\tНормализованный номер: +{self.normalize_phone}\n"
            f"\tЛучшее совпадение:\n"
            f"\t\tКод:{best_match.get('code')}\n"
            f"\t\tНаименование:{best_match.get('name')}\n"
            f"\tЛучшая длина: {best_length}")


if __name__ == "__main__":
    pass
