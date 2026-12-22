# Годовой проект по машинному обучению

**Тема:** Классификация текста классическими методами

**Участники проекта:** Вензик Данила, Соколов Александр, Чугунов Владислав

**Куратор:** Панчук Георгий

<img width="1280" height="1074" alt="photo_2026-10-06_18-28-51" src="https://github.com/user-attachments/assets/335ddfb5-9637-470b-8a1e-9bed779e860a" />

## План работы


### 1. Старт и планирование

**Дедлайн: 6 октября**

- Чат с куратором, знакомство
- Фиксация темы и плана на год
- Выбор датасета
- GitHub-репозиторий + README (тема, команда, куратор, план)
- Ссылка в peer-reviewer и куратору

### 2. Разведочный анализ данных (EDA) и предобработка данных

**Дедлайн: 27 октября**

- Загрузка и первичный осмотр данных
- Предобработка данных - чистка, токенизация, лемматизация
- Баланс классов, длины текстов, частотные слова
- Визуализации: barplot классов, гистограммы длин, wordcloud
- Выводы EDA

### 3. Первые ML-модели

**Дедлайн: 27 ноября**

- Выбор метрики (F1-macro, Accuracy, confusion matrix)
- Векторизация текста TF-IDF (TF-IDF с n-граммами)
- Построение Baseline моделей: Naive Bayes, Logistic Regression, SVM
- Сравнение моделей, таблица метрик

### 4. ML-сервис (FastAPI)

**Дедлайн: 15 декабря** _(также ДЗ по «Инструментам разработки»)_

- Сохранение модели и векторизатора
- FastAPI-сервис
- Docker


### 5. Улучшение ML-модели

**Дедлайн: 15 марта**

- Feature engineering: Word2Vec vs TF-IDF
- Feature selection (chi2, mutual information)
- Char n-граммы, ансамбли
- Анализ типичных ошибок

### 6. Нейронные сети

**Дедлайн: 5 мая**

- MLP на TF-IDF и Word2Vec
- Sentence-transformers как фичи + LogReg/SVM
- Сравнение: TF-IDF vs Word2Vec vs sentence-transformers
- Выводы о приросте от DL

### 7. Финальные доработки

**Дедлайн: ~начало июня**

- MLflow: логирование экспериментов
- Воспроизводимость: seed, requirements
- Переобучение лучшей модели
- Финальный анализ ошибок и устойчивости
- Тест на новых примерах

## Вход и история прогнозов

Для входа задайте в `.env` случайный `JWT_SECRET` длиной от 32 байт. Ключ можно создать командой `openssl rand -hex 32`. Сохраните его при перезапуске, чтобы выданные токены продолжили действовать. Срок задаётся в `ACCESS_TOKEN_EXPIRE_MINUTES`, по умолчанию 60 минут.

В [Swagger](http://localhost:8000/docs) откройте `POST /auth/register` и передайте `username` и `password` в JSON. В ответе будут `id` и `username`. Нажмите **Authorize** и введите те же данные. Swagger отправит форму на `POST /auth/token` и добавит токен к запросам.

Для примеров в Bash выполните `POST /auth/token` и вставьте значение `access_token` без префикса `Bearer` при запросе `read`.

```bash
API=http://localhost:8000
read -rsp 'Токен: ' TOKEN
echo
curl -sS -H "Authorization: Bearer $TOKEN" "$API/history?page=1&page_size=5"
```

После подключения модели можно отправить заголовок и сверить ответ с первой записью в истории.

```bash
curl -sS "$API/info"
curl -sS -X POST "$API/forward" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"Company raises its full-year earnings forecast"}'
curl -sS -H "Authorization: Bearer $TOKEN" "$API/history?page=1&page_size=5"
```

Сверьте `id` записи с `prediction_id`, текст с исходным заголовком, а метку и версию модели с ответом `/forward`. Прогнозы без токена не входят в личную историю.

Записи отсортированы от новых к старым. Параметр `page_size` принимает значения от 1 до 100, по умолчанию 5. Поле `total` показывает число записей после фильтрации до разбиения на страницы. Пример фильтра по метке и выборки за 21 декабря 2026 года по UTC приведён ниже.

```bash
curl -sS -H "Authorization: Bearer $TOKEN" "$API/history?label=NEUTRAL"
PERIOD='date_from=2026-12-21T00:00:00Z&date_to=2026-12-22T00:00:00Z'
curl -sS -H "Authorization: Bearer $TOKEN" "$API/history?$PERIOD"
```

Следующая команда удалит прогнозы текущего пользователя за указанный период. Для удаления обязательны обе даты в UTC с `Z`. Начало периода включается, конец исключается. При повторном удалении без новых записей сервер вернёт `{"deleted":0}`.

```bash
curl -sS -X DELETE -H "Authorization: Bearer $TOKEN" "$API/history?$PERIOD"
unset TOKEN
```

Для проверки кода выполните `pytest`, `ruff check .` и `ruff format --check .`.
