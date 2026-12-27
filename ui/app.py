import os
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
EXAMPLES = {
    "Рост прибыли": "NVIDIA reports record-breaking revenue and profits surge 50%",
    "Падение акций": "NVIDIA shares plunge 30% after massive financial scandal",
    "Заседание совета": "The board will meet on Tuesday",
}
LABELS = {
    "POSITIVE": ("Позитивная", "↗"),
    "NEGATIVE": ("Негативная", "↘"),
    "NEUTRAL": ("Нейтральная", "→"),
}


def choose_example(text: str) -> None:
    st.session_state.headline = text
    st.session_state.result = None


def headers() -> dict[str, str]:
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def logout() -> None:
    st.session_state.pop("pending_delete", None)
    st.session_state.pop("deleted", None)
    for key in ("token", "username", "result", "headline", "page", "tone", "start", "end"):
        st.session_state.pop(key, None)


def expire_session() -> None:
    st.session_state.expired = True
    st.rerun()


def account() -> None:
    if st.session_state.pop("expired", False):
        logout()
        st.warning("Сессия истекла. Войдите снова.")
    if headers():
        name, action = st.columns([3, 1], vertical_alignment="center")
        name.text("Личный кабинет  ·  " + st.session_state.username)
        action.button("Выйти", on_click=logout, width="stretch")
        return
    with st.expander("Вход и регистрация · Сохраняйте прогнозы в личной истории"):
        with st.form("account", clear_on_submit=True):
            username = st.text_input("Имя пользователя", max_chars=100).strip()
            password = st.text_input("Пароль", type="password")
            left, right = st.columns(2)
            login = left.form_submit_button("Войти", type="primary", width="stretch")
            register = right.form_submit_button("Создать аккаунт", width="stretch")
        if not (login or register):
            return
        if not username or not password.strip():
            st.warning("Укажите имя и пароль.")
            return
        credentials = {"username": username, "password": password}
        try:
            if register:
                created = requests.post(f"{API}/auth/register", json=credentials, timeout=10)
                if created.status_code == 400:
                    st.warning("Имя уже занято. Войдите или выберите другое имя.")
                    return
                created.raise_for_status()
            response = requests.post(f"{API}/auth/token", data=credentials, timeout=10)
            if response.status_code == 401:
                st.error("Неверное имя или пароль.")
                return
            response.raise_for_status()
            st.session_state.token = response.json()["access_token"]
            st.session_state.username = username
            st.session_state.result = None
            st.rerun()
        except (requests.RequestException, ValueError, KeyError):
            st.error("Не удалось войти. Проверьте доступность API и повторите вход.")


def first_page() -> None:
    st.session_state.pop("pending_delete", None)
    st.session_state.page = 1


def deletion(params: dict[str, str], total: int) -> None:
    # DELETE поддерживает только даты. Не удаляем скрытые фильтром записи.
    if "label" in params or not {"date_from", "date_to"} <= params.keys():
        st.caption("Для удаления выберите обе даты и тональность «Все».")
        return
    period = {key: params[key] for key in ("date_from", "date_to")}
    selection = (period, total)
    if st.session_state.get("pending_delete") != selection:
        st.session_state.pop("pending_delete", None)
        if st.button("Удалить за период", icon=":material/delete:"):
            st.session_state.pending_delete = selection
            st.rerun()
        return
    st.warning(
        f"Удалить ваши прогнозы с {st.session_state.start:%d.%m.%Y} "
        f"по {st.session_state.end:%d.%m.%Y} включительно (UTC)? "
        f"Записей на всех страницах — {total}. Восстановить их нельзя."
    )
    cancel, confirm = st.columns(2)
    if cancel.button("Отмена", width="stretch"):
        st.session_state.pop("pending_delete", None)
        st.rerun()
    if confirm.button("Подтвердить удаление", width="stretch"):
        st.session_state.pop("pending_delete", None)
        try:
            response = requests.delete(
                f"{API}/history", headers=headers(), params=period, timeout=10
            )
            if response.status_code == 401:
                expire_session()
            response.raise_for_status()
            st.session_state.deleted = int(response.json()["deleted"])
        except (requests.RequestException, ValueError, KeyError, TypeError):
            st.error("Не удалось подтвердить удаление. Обновите историю перед повтором.")
            return
        first_page()
        st.rerun()


def history() -> None:
    deleted = st.session_state.pop("deleted", None)
    if deleted is not None:
        st.success(f"Удалено записей — {deleted}.")
    tone, start, end = st.columns([1.3, 1, 1])
    label = tone.selectbox(
        "Тональность",
        ["Все", *LABELS],
        format_func=lambda key: LABELS[key][0] if key in LABELS else key,
        key="tone",
        on_change=first_page,
    )
    since = start.date_input("С даты · UTC", None, key="start", on_change=first_page)
    until = end.date_input("По дату · UTC", None, key="end", on_change=first_page)
    if since and until and since > until:
        st.warning("Дата начала должна быть не позже даты окончания.")
        return
    page = st.session_state.get("page", 1)
    params = {"page": str(page), "page_size": "5"}
    if label != "Все":
        params["label"] = label
    if since:
        params["date_from"] = f"{since}T00:00:00Z"
    if until:
        # API исключает верхнюю границу, поэтому передаём начало следующего дня.
        params["date_to"] = f"{until + timedelta(days=1)}T00:00:00Z"
    try:
        response = requests.get(f"{API}/history", headers=headers(), params=params, timeout=10)
        if response.status_code == 401:
            expire_session()
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        st.error("Не удалось загрузить историю. Проверьте подключение к API.")
        return
    total = data["total"]
    pages = max(1, (total + 4) // 5)
    if page > pages:
        st.session_state.page = pages
        st.rerun()
    if not total:
        st.session_state.pop("pending_delete", None)
        st.info("Нет записей по фильтрам." if len(params) > 2 else "Здесь появятся ваши прогнозы.")
        return
    for item in data["items"]:
        title, arrow = LABELS[item["label"]]
        date = datetime.fromisoformat(item["created_at"])
        st.html(f"""
            <div class="record">
              <span class="{item["label"]}">{arrow} {title}</span>
              <small>№{int(item["id"])} · {date:%d.%m.%Y %H:%M} UTC</small>
              <div>{escape(item["text"])}</div>
            </div>
        """)
    prev, count, nxt = st.columns([1, 2, 1], vertical_alignment="center")
    count.caption(f"Страница {page} из {pages} · Записей {total}")
    if prev.button("← Назад", disabled=page == 1, width="stretch"):
        st.session_state.page = page - 1
        st.rerun()
    if nxt.button("Далее →", disabled=page == pages, width="stretch"):
        st.session_state.page = page + 1
        st.rerun()
    deletion(params, total)


def analyze(text: str) -> None:
    st.session_state.result = None
    if not text.strip():
        st.warning("Введите заголовок или выберите пример.")
        return
    try:
        response = requests.post(
            f"{API}/forward", json={"text": text}, headers=headers(), timeout=15
        )
        if response.status_code == 401:
            expire_session()
        response.raise_for_status()
        first_page()
        data = response.json()
        if data["label"] not in LABELS:
            raise ValueError
        st.session_state.result = (
            text,
            data["label"],
            data["prediction_id"],
            data["model_version"],
            data["probabilities"],
        )
    except requests.Timeout:
        st.error("Сервис не ответил за 15 секунд. Попробуйте позже.")
    except requests.HTTPError as error:
        if error.response.status_code == 422:
            st.error("Проверьте текст заголовка. Допустимо от 1 до 5000 символов.")
        else:
            st.error("Сервис не смог сохранить прогноз. Попробуйте позже.")
    except (requests.RequestException, ValueError, KeyError, TypeError):
        st.error("Не удалось получить прогноз. Проверьте подключение к FastAPI.")


def main() -> None:
    st.set_page_config(page_title="FinTone · Анализ новостей", page_icon="📈")
    st.html(Path(__file__).with_name("style.css"))
    st.html("""
        <div class="cover">
          <div class="brand">FinTone <span> / &nbsp; КЛАССИФИКАЦИЯ ТЕКСТА</span></div>
          <div class="title">Тональность финансовых новостей</div>
        </div>
    """)
    account()
    if headers():
        analysis_tab, history_tab = st.tabs(["Анализ новости", "Моя история"])
        with analysis_tab:
            analysis()
        with history_tab:
            history()
    else:
        analysis()


def analysis() -> None:
    st.caption("Попробуйте на примере")
    for column, (name, example) in zip(st.columns(3), EXAMPLES.items(), strict=True):
        column.button(name, on_click=choose_example, args=(example,), width="stretch")

    text = st.text_area(
        "Заголовок на английском",
        key="headline",
        height=112,
        max_chars=5000,
        placeholder="Например, Apple reports record quarterly earnings…",
    )
    if st.button("Определить тональность  →", type="primary", width="stretch"):
        with st.spinner("Анализируем заголовок…"):
            analyze(text)

    # Перерисовка страницы не должна создавать ещё один прогноз в базе.
    result = st.session_state.get("result")
    if result and result[0] == text:
        _, label, number, version, *scores = result
        title, arrow = LABELS[label]
        st.html(f"""
            <div class="result {label}">
              <div class="arrow">{arrow}</div>
              <div><small>ТОНАЛЬНОСТЬ · {label}</small><br><b>{title}</b></div>
              <div class="meta">Прогноз №{escape(str(number))}<br>
              Модель {escape(str(version))}</div>
            </div>
        """)
        if scores:
            show_scores(scores[0])
    if headers():
        st.caption("Прогнозы сохраняются во вкладке «Моя история».")
    else:
        st.caption("Гостевые прогнозы сохраняются в базе, но не попадают в личную историю.")
    with st.expander("О модели"):
        st.write(
            "Для классификации используется логистическая регрессия, обученная на "
            "англоязычных финансовых текстах. Признаки модели включают TF-IDF по "
            "униграммам и биграммам, а также количество слов в исходном заголовке. "
            "Тональность определяется по классу с наибольшей вероятностью."
        )


def show_scores(scores: dict[str, float]) -> None:
    rows = []
    for key in sorted(LABELS, key=scores.__getitem__, reverse=True):
        pct = scores[key] * 100
        value = f"{pct:.2f}".replace(".", ",")
        rows.append(f"""
            <div class="score">
              <span>{LABELS[key][0]}</span>
              <div class="track"><div class="{key}" style="width:{pct:.4f}%"></div></div>
              <strong>{value} %</strong>
            </div>
        """)
    st.html('<div class="scores"><b>Вероятности классов</b>' + "".join(rows) + "</div>")


if __name__ == "__main__":
    main()
