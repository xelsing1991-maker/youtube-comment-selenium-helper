import time
import os
from datetime import datetime  # Импортируем модуль datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from http import cookiejar
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Настройки
SEARCH_QUERY = os.getenv('YOUTUBE_SEARCH_QUERY', 'python')
# Добавляем текущую дату в комментарий
current_date = datetime.now().strftime("%Y-%m-%d")  # Форматируем дату
REPORT_FILE = os.getenv('YOUTUBE_REPORT_FILE', 'comment_report.txt')
COOKIES_FILE = os.getenv('YOUTUBE_COOKIES_FILE', 'cookies.txt')
commented_videos = set()  # Множество для хранения уже прокомментированных видео

def create_driver():
    # Создаем экземпляр браузера Chrome
    options = Options()
    options.add_argument("--start-maximized")  # Максимизируем окно
    options.add_argument("--lang=ru")  # Устанавливаем язык на русский
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def load_cookies(driver):
    # Загружаем куки из файла в формате Netscape
    driver.get("https://www.youtube.com")
    time.sleep(3)  # Ждем загрузки страницы

    # Загрузка куки из файла
    cookies = cookiejar.MozillaCookieJar()
    cookies.load(COOKIES_FILE, ignore_discard=True, ignore_expires=True)

    for cookie in cookies:
        driver.add_cookie({
            'name': cookie.name,
            'value': cookie.value,
            'domain': cookie.domain,
            'path': cookie.path,
            'expires': cookie.expires
        })

    driver.refresh()  # Обновляем страницу для применения куки

def search_new_videos(driver):
    driver.get(f"https://www.youtube.com/results?search_query={SEARCH_QUERY}")
    time.sleep(3)

    # Получаем список видео
    video_elements = driver.find_elements(By.XPATH, '//*[@id="video-title"]')
    new_video_links = []
    video_titles = []  # Список для хранения названий видео

    for video in video_elements:
        video_link = video.get_attribute("href")
        video_title = video.get_attribute("title")  # Получаем заголовок видео
        if video_link not in new_video_links:  # Убедимся, что видео уникально
            new_video_links.append(video_link)
            video_titles.append(video_title)  # Сохраняем заголовок видео

    return new_video_links, video_titles  # Возвращаем и ссылки, и названия видео

def post_comment(driver, video_url, comment):
    driver.get(video_url)
    time.sleep(3)

    # Прокрутите вниз до раздела комментариев
    driver.execute_script("window.scrollTo(0, 1000);")
    time.sleep(3)

    try:
        # Найдите текстовое поле для ввода комментария по тексту "Add a comment..."
        placeholder = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, '//yt-formatted-string[text()="Add a comment..."]'))
        )

        # Кликаем на поле
        placeholder.click()
        time.sleep(1)

        # Введите комментарий
        comment = ''.join(c for c in comment if ord(c) < 0x10000)
        comment_box = driver.find_element(By.XPATH, '//div[@id="contenteditable-root"]')
        comment_box.send_keys(comment)
        time.sleep(1)

        # Найдите кнопку "Comment"
        send_button = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, '//button[contains(@aria-label, "Comment")]'))
        )

        # Если кнопка активна, нажмите на неё
        if send_button.is_enabled():
            send_button.click()
            time.sleep(1)
            print(f"Комментарий оставлен к видео: {video_url}")
        else:
            print("Кнопка 'Comment' не активна.")

    except Exception as e:
        print(f"Ошибка при отправке комментария: {e}")

def main():
    if not os.getenv('YOUTUBE_COMMENT', '').strip():
        raise ValueError('Задайте YOUTUBE_COMMENT')
    driver = create_driver()

    try:
        load_cookies(driver)  # Загружаем куки
        new_video_links, video_titles = search_new_videos(driver)

        report = []

        for video_url, title in zip(new_video_links, video_titles):  # Используем zip для соединения ссылок и заголовков
            if video_url not in commented_videos:  # Проверяем, был ли уже прокомментирован это видео
                # Добавляем название видео в комментарий
                comment_with_title = os.environ['YOUTUBE_COMMENT']
                post_comment(driver, video_url, comment_with_title)
                commented_videos.add(video_url)  # Добавляем видео в множество прокомментированных
                report.append(f"Комментарий оставлен к видео: {title} ({video_url})")  # Добавляем название видео в отчет
            else:
                print(f"Комментарий уже оставлен к видео: {title} ({video_url})")

        # Сохраните отчет
        with open(REPORT_FILE, 'w', encoding='utf-8') as report_file:
            for entry in report:
                report_file.write(entry + "\n")

    finally:
        driver.quit()

if __name__ == "__main__":
    main()
