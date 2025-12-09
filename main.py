from loguru import logger
from app.classes.arcea import ARCEAsearcher


def main():

    try:
        while True:
            # Инициируем экземпляр класса
            arcea_searcher = ARCEAsearcher()
            input_phone = input("Введите ваш номер телефона:")

            # Поиск совпадения
            arcea_searcher.start_find(input_phone)

    except KeyboardInterrupt:
        logger.info(f"Цикл остановлен")


if __name__ == "__main__":
    main()


