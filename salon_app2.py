# -*- coding: utf-8 -*-
"""
Created on Tue Aug 26 13:55:34 2025

@author: olve
"""

import streamlit as st
import pandas as pd
from telethon import TelegramClient, events
import re
from datetime import datetime
import asyncio
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import os
import threading

# --- Налаштування Telegram API ---
# Ваші API-дані, які не змінюються
API_ID = 28827902
API_HASH = '570a58b3196f392d2c754ff123c9929f'
CHANNEL_ID = -4914800011

# --- Функції для парсингу та аналізу даних ---
# (Код функцій parse_daily_report() та generate_monthly_report()
# залишився без змін, тому для стислості ми його опускаємо,
# але ви повинні вставити його сюди)

# --- Логіка підключення до Telegram у фоновому режимі ---
def telegram_listener():
    # Цей потік запускається тільки один раз
    asyncio.set_event_loop(asyncio.new_event_loop())
    client = TelegramClient('session_name', API_ID, API_HASH)
    
    @client.on(events.NewMessage(chats=CHANNEL_ID))
    async def my_event_handler(event):
        if "Звіт за" in event.message.text:
            try:
                daily_df = parse_daily_report(event.message.text)
                with open('all_reports.csv', 'a', encoding='utf-8') as f:
                    daily_df.to_csv(f, header=f.tell()==0, index=False)
            except Exception as e:
                pass # Ігноруємо помилки, щоб не зупиняти потік

    with client:
        client.loop.run_until_disconnected()

# --- Інтерфейс програми Streamlit ---
st.set_page_config(page_title="Аналіз даних по салону Venska Easy Body Луцьк", layout="wide")
st.title("📊 Аналіз даних по салону Venska Easy Body Луцьк")

# Ініціалізація стану
if 'phone_number' not in st.session_state:
    st.session_state.phone_number = None
if 'code_sent' not in st.session_state:
    st.session_state.code_sent = False
if 'connected' not in st.session_state:
    st.session_state.connected = False

# Початкова форма для введення номера телефону
if not st.session_state.connected:
    st.header("Крок 1: Підключення до Telegram")
    st.info("Введіть ваш номер телефону (у міжнародному форматі, наприклад, +380...)")
    
    phone_number_input = st.text_input("Номер телефону:")
    connect_button = st.button("Підключитись")

    if connect_button and phone_number_input:
        st.session_state.phone_number = phone_number_input
        st.session_state.code_sent = True
        st.success("Код відправлено! Перевірте ваш Telegram.")
        st.experimental_rerun()

# Форма для введення коду
if st.session_state.code_sent and not st.session_state.connected:
    st.header("Крок 2: Введення коду")
    code_input = st.text_input("Код з Telegram:")
    submit_code_button = st.button("Підтвердити")

    if submit_code_button and code_input:
        try:
            client = TelegramClient('session_name', API_ID, API_HASH)
            # Виконуємо синхронний вхід для отримання сесії
            client.connect()
            client.start(phone=st.session_state.phone_number, code_callback=lambda: code_input)
            st.session_state.connected = True
            st.success("Успішно підключено до Telegram!")
            st.experimental_rerun()
        except Exception as e:
            st.error(f"Невірний код. Спробуйте ще раз. Помилка: {e}")

# Після успішного підключення
if st.session_state.connected:
    st.success("Програма підключена до Telegram і чекає на нові звіти. Дані зберігаються у файл all_reports.csv.")
    
    # Запуск фонового потоку, якщо він ще не запущений
    if 'listener_thread' not in st.session_state:
        thread = threading.Thread(target=telegram_listener, daemon=True)
        thread.start()
        st.session_state.listener_thread = thread
    
    st.header("Крок 3: Аналіз даних")

    # Відображення кількості звітів
    if os.path.exists('all_reports.csv'):
        df = pd.read_csv('all_reports.csv')
        num_reports = df['Date'].nunique()
        st.info(f"Зібрано **{num_reports}** звітів.")
    else:
        st.warning("Файл зі звітами ще не створено.")

    if st.button("Створити/Оновити місячний звіт"):
        if not os.path.exists('all_reports.csv'):
            st.error("Файл 'all_reports.csv' не знайдено.")
        else:
            try:
                all_reports_df = pd.read_csv('all_reports.csv')
                report = generate_monthly_report(all_reports_df)
                if report:
                    st.header("Підсумковий місячний звіт")
                    st.markdown("---")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.subheader("💰 Загальна виручка за місяць")
                        st.metric(label="Загальна сума", value=f"{report['Загальна виручка']:,} грн".replace(",", " "))
                    with col2:
                        st.subheader("Розподіл оплати")
                        st.image(report['Графік оплати'], caption='Розподіл оплати (готівка/карта)')
                    st.markdown("---")
                    st.subheader("Виручка за майстрами")
                    st.dataframe(report['Виручка по майстрах'])
                    st.image(report['Графік по майстрах'], caption='Розподіл виручки по майстрах')
                    st.markdown("---")
                    st.subheader("Найпопулярніші послуги")
                    st.dataframe(report['Виручка по послугах'])
                    st.image(report['Графік по послугах'], caption='Топ-5 найпопулярніших послуг')
            except Exception as e:
                st.error(f"Виникла помилка під час обробки даних: {e}")