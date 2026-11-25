# -*- coding: utf-8 -*-
"""Business Simulator Alfa-Kurs, v9 MVP. Python 3.9+.

Transparent toy economics, not a financial forecast. No hidden AI dependency.
"""
from __future__ import annotations

import html
import io
import hashlib
import json
import logging
import os
import random
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections import Counter
import csv
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

from dotenv import load_dotenv
import coffee_model
import industry_model
from PIL import Image, ImageDraw, ImageFont
from telegram import BotCommand, BotCommandScopeChat, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
LOG = logging.getLogger("alfa-simulator")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN")
SAVE = Path(os.getenv("GAME_STATE_PATH", str(Path(__file__).with_name("simulator_v9_games.json"))))
VERSION = 9
ROUNDS = 6
PROMO = "Симулятор"
CATALOG = "https://kurs.alfabank.ru/courses/"
PLUS = "https://kurs.alfabank.ru/subscriptions/subscription/"
PLUS_CATALOG = "https://kurs.alfabank.ru/subscriptions/subscription/catalog/"

COURSES = {
    "start": ("Первые шаги в бизнесе", "https://kurs.alfabank.ru/courses/prosto-o-slozhnom/"),
    "finance": ("Как управлять финансами", "https://kurs.alfabank.ru/courses/kak-upravlyat-finansami/"),
    "money": ("Где взять деньги на бизнес", "https://kurs.alfabank.ru/courses/gde-vzyat-dengi-na-biznes/"),
    "marketing": ("Интернет-маркетинг для малого бизнеса", "https://kurs.alfabank.ru/courses/internet-marketing-dlya-malogo-biznesa/"),
    "service": ("Вау-сервис, который продаёт", "https://kurs.alfabank.ru/courses/vau-servis-kotoryj-prodayot/"),
    "team": ("Как управлять командой", "https://kurs.alfabank.ru/courses/kak-upravlyat-komandoi/"),
    "coffee": ("Как открыть кофейню", "https://kurs.alfabank.ru/courses/kak-otkryt-kofejnyu/"),
}

# Price and COGS both per *paid order* (COGS includes direct fulfillment).
# Fixed monthly includes typical rent, existing payroll, routine software, etc.
# All monetary amounts and demand assumptions below are game inputs.
BUSINESSES = {
    "coffee": {
        "icon": "", "name": "Кофейня", "story": "Ваша первая кофейня на оживлённой улице. Аренда подписана, оборудование уже стоит.",
        "owner": "Вы управляете кофейней и собираетесь перезапустить самое важное предложение.",
        "unit": "чеков", "customer": "гость", "fixed": 140000, "demand": 610, "capacity": 760, "capital": 530000,
        "good": "Вкусно и быстро. Забегу ещё перед работой!", "mixed": "Вкусно, но не всегда успеваю заказать до работы.",
        "channel": "соседский чат и карты", "team": "очередь у стойки", "product_note": "гости чаще заходят за привычным быстрым перекусом",
        "products": [
            ("Кофе на каждый день", 260, 84, 1.28, 80000, "Массовый продукт: частые покупки, но небольшой заработок с чека."),
            ("Кофе + завтрак", 390, 150, 1.00, 105000, "Сбалансированный средний чек и понятная аудитория."),
            ("Авторские напитки", 490, 210, .80, 130000, "Выше чек, но сложнее убедить купить с первого раза."),
        ],
    },
    "shop": {
        "icon": "", "name": "Магазин одежды", "story": "Вы открыли небольшую точку и страницу магазина. Первая партия товара уже на складе.",
        "owner": "Ваш магазин одежды работает, но вы решили переосмыслить ассортимент и экономику.",
        "unit": "покупок", "customer": "покупатель", "fixed": 158000, "demand": 155, "capacity": 220, "capital": 620000,
        "good": "Наконец-то нашёл вещи, которые действительно буду носить.", "mixed": "Всё нравится, но выбор размеров не всегда большой.",
        "channel": "местный блог и витрина", "team": "примерочные и сборка заказов", "product_note": "люди сравнивают ассортимент с маркетплейсами",
        "products": [
            ("Базовые футболки и лонгсливы", 1800, 900, 1.34, 90000, "Проще продавать, зато каждый чек даёт меньше маржи."),
            ("Капсула на каждый день", 2900, 1450, 1.0, 135000, "Сочетание чека, ассортимента и спроса."),
            ("Ограниченные коллекции", 4200, 2220, .69, 180000, "Больше потенциальная маржа, выше риск залежавшихся остатков."),
        ],
    },
    "beauty": {
        "icon": "", "name": "Студия красоты", "story": "Вы арендовали студию и собрали первых мастеров. Календарь записей только начал заполняться.",
        "owner": "У вас уже есть студия; вы перезапускаете ключевую услугу, чтобы улучшить прибыльность.",
        "unit": "визитов", "customer": "клиент", "fixed": 147000, "demand": 155, "capacity": 190, "capital": 490000,
        "good": "Удобно записаться, и мастер сделал именно то, что я хотела.", "mixed": "Запись удобная, но пришлось немного подождать.",
        "channel": "рекомендации клиентов и геосервисы", "team": "плотный график мастеров", "product_note": "постоянные клиенты приносят больше предсказуемости",
        "products": [
            ("Экспресс-процедура", 1700, 550, 1.28, 65000, "Высокая доступность цены и больше нагрузки на расписание."),
            ("Комплексная услуга", 2800, 970, 1.0, 100000, "Заметный чек и регулярный спрос."),
            ("Премиальный уход", 4400, 1720, .69, 145000, "Выше прибыль с визита, но спрос ограничен."),
        ],
    },
    "ecom": {
        "icon": "", "name": "Интернет-магазин", "story": "Сайт готов, коробки ждут отправки, и вы скоро получите первые заказы.",
        "owner": "Вы управляете интернет-магазином и меняете главную товарную линейку.",
        "unit": "заказов", "customer": "покупатель", "fixed": 87000, "demand": 145, "capacity": 220, "capital": 510000,
        "good": "Упаковка аккуратная, доставили быстро — советую!", "mixed": "Товар хороший, но доставку хотелось бы быстрее.",
        "channel": "обзоры в соцсетях", "team": "упаковка и доставка", "product_note": "стоимость доставки и возвраты влияют на маржу",
        "products": [
            ("Недорогие полезные мелочи", 1300, 720, 1.42, 65000, "Заказов много, но каждая ошибка заметно съедает прибыль."),
            ("Товары для дома", 2400, 1200, 1.0, 105000, "Понятная средняя покупка, умеренная маржа."),
            ("Наборы и подарки", 3600, 1900, .73, 135000, "Высокий чек, но покупки происходят реже."),
        ],
    },
    "school": {
        "icon": "", "name": "Онлайн-школа", "story": "Вы собрали первую программу и ждёте первых учеников. Эксперты готовы проводить занятия.",
        "owner": "Ваша школа уже обучает людей; теперь вы обновляете основной образовательный продукт.",
        "unit": "оплат", "customer": "ученик", "fixed": 115000, "demand": 65, "capacity": 86, "capital": 465000,
        "good": "Уроки полезные, смог сразу применить знания.", "mixed": "Материал хороший, но хочется больше обратной связи.",
        "channel": "бесплатный вебинар и рекомендации", "team": "проверка домашних заданий", "product_note": "качество обучения влияет на рекомендации и возвраты",
        "products": [
            ("Мини-курс", 3200, 900, 1.40, 70000, "Много доступных покупок, но сложно оплачивать поддержку."),
            ("Групповая программа", 6900, 2600, 1.0, 110000, "Умеренный объём и качественная поддержка."),
            ("Курс с наставником", 14900, 7400, .49, 150000, "Большой чек при высокой себестоимости работы экспертов."),
        ],
    },
    "agency": {
        "icon": "", "name": "Маркетинговое агентство", "story": "Вы собрали небольшую команду, и теперь нужно превратить первые переговоры в оплаченные проекты.",
        "owner": "Агентство работает, но вы заново выбираете главное предложение для клиентов.",
        "unit": "контрактов", "customer": "заказчик", "fixed": 87000, "demand": 7, "capacity": 10, "capital": 460000,
        "good": "Команда не просто делает задачи, а думает о результате.", "mixed": "Сильная идея, но согласования заняли больше времени, чем ожидали.",
        "channel": "профессиональные рекомендации и кейсы", "team": "загрузка специалистов", "product_note": "долгие согласования могут съедать маржу проектов",
        "products": [
            ("Аудиты и экспресс-стратегии", 25000, 10500, 1.45, 45000, "Больше коротких проектов, меньше предсказуемой выручки."),
            ("Маркетинг на сопровождении", 42000, 20000, 1.0, 85000, "Повторяемая работа и стабильный чек."),
            ("Комплексный стратегический проект", 80000, 41000, .59, 125000, "Выше чек, сложнее продажи и больше риск загрузки."),
        ],
    },
    "food": {
        "icon": "", "name": "Доставка еды", "story": "Кухня готова принимать заказы, в приложении уже появились первые просмотры меню.",
        "owner": "Ваша доставка еды работает; вы тестируете новую основу меню.",
        "unit": "доставок", "customer": "гость", "fixed": 178000, "demand": 950, "capacity": 1150, "capital": 570000,
        "good": "Привезли горячим и вовремя — закажу снова.", "mixed": "Вкусно, но на ужин пришлось подождать.",
        "channel": "карты, агрегаторы и соседские чаты", "team": "кухня и курьеры", "product_note": "каждая минута доставки влияет на повторные заказы",
        "products": [
            ("Обеды по доступной цене", 450, 290, 1.45, 90000, "Большой поток, но тонкая маржа после упаковки и доставки."),
            ("Комбо-наборы", 690, 380, 1.0, 115000, "Понятная покупка с запасом маржи."),
            ("Премиальное меню", 990, 610, .71, 150000, "Сложнее оправдать цену, выше качество ингредиентов."),
        ],
    },
    "app": {
        "icon": "", "name": "IT-сервис", "story": "Ваш сервис запущен. Первые пользователи зарегистрировались, но платить готовы не все.",
        "owner": "У вашего IT-сервиса уже есть пользователи; вы пересобираете платный тариф.",
        "unit": "оплат подписки", "customer": "пользователь", "fixed": 95000, "demand": 140, "capacity": 205, "capital": 540000,
        "good": "Задачу стал решать за пять минут вместо получаса.", "mixed": "Удобно, но иногда не понимаю, как включить нужную функцию.",
        "channel": "профессиональные сообщества и рекомендации", "team": "поддержка и разработка", "product_note": "удержание пользователей важно не меньше новых регистраций",
        "products": [
            ("Доступный базовый тариф", 690, 145, 1.45, 75000, "Много небольших оплат, важно не раздувать поддержку."),
            ("Командная подписка", 1390, 270, 1.0, 115000, "Лучше выручка на клиента при умеренном спросе."),
            ("Премиум для бизнеса", 3490, 950, .43, 165000, "Большой чек, но клиентам нужны убедительные преимущества."),
        ],
    },
}

PRICE_CHOICES = [
    ("Сделать доступнее", .90, 1.23, "Заказов вероятно больше, прибыль с одного меньше."),
    ("Оставить рыночную цену", 1.00, 1.00, "Сбалансировать спрос и маржу."),
    ("Взять за дополнительную ценность", 1.17, .78, "Больше на заказе, но не все готовы платить."),
]

# The next five decisions affect the economics and can create delayed effects.
FEEDBACK_CHOICES = [
    ("Улучшить опыт клиентов", "service", "Потратить деньги на качество и доверие."),
    ("Вернуть клиентов на повторную покупку", "loyalty", "Вложиться в возвращаемость, не только в первый заказ."),
    ("Провести акцию для новых заказов", "discount", "Быстрее увеличить спрос, пожертвовав ценой."),
]
MARKETING_CHOICES = [
    ("Запустить заметную рекламу", "ads", "Вложить 65 000 ₽ в привлечение за один месяц."),
    ("Пойти через партнёров", "partner", "Вложить 25 000 ₽, получить более умеренный поток."),
    ("Работать с текущими клиентами", "retain", "Вложить 18 000 ₽ в возвращаемость и рекомендации."),
]
CAPACITY_CHOICES = [
    ("Нанять и расшириться", "hire", "Рост мощности и постоянных затрат."),
    ("Настроить процессы", "process", "Разовая инвестиция в эффективность."),
    ("Сохранить компактную модель", "lean", "Меньше риска, но ограничение по объёму."),
]
FINAL_CHOICES = [
    ("Инвестировать в рост", "grow", "Вложить деньги и попробовать увеличить оборот."),
    ("Поднять маржинальность", "margin", "Улучшить экономику заказа и не гнаться за количеством."),
    ("Привлечь деньги на ускорение", "loan", "Получить ликвидность, принять будущие обязательства."),
    ("Выбрать устойчивый темп", "steady", "Сохранить запас и работать с текущими клиентами."),
]


def rub(value):
    return ("−" if value < 0 else "") + f"{abs(int(round(value))):,}".replace(",", " ") + " ₽"


def pct(value):
    return str(round(value)) + "%"


def esc(x):
    return html.escape(str(x), quote=True)


def tracked_url(url, game=None):
    """Attribute every Alfa-Kurs click to simulator and selected business."""
    parts = urlsplit(url)
    params = dict(parse_qsl(parts.query, keep_blank_values=True))
    params.update({
        "utm_source": "tg",
        "utm_medium": "organic",
        "utm_campaign": "simulator",
        "utm_content": str(game.get("business", "not_selected")) if game else "not_selected",
        "promocode": "Симулятор",
    })
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))



SURPRISES = [
 ("Поставка сорвалась", " Поставщик подвёл прямо перед наплывом заказов. Клиенты ждут — ваш ход?",
  [("Честно предупредить и предложить замену", -18000, 8, "negotiation", "care", "Успел объясниться и предложил альтернативу: клиенты остались, но срочная закупка стоила 18 000 ₽."),
   ("Закупить любой ценой", -72000, 1, "plan", "impulsive", "Товар приехал вовремя, но аварийная закупка съела 72 000 ₽. Скорость не всегда равна прибыли."),
   ("Ничего не говорить", -95000, -19, "turnaround", "avoid", "Покупатели потребовали возвраты и компенсации. Потери 95 000 ₽ плюс репутационный урон.")]),
 ("Негативный пост стал вирусным", " Клиент выложил жалобу, её активно пересылают. Как будете восстанавливать репутацию?",
  [("Разобраться и исправить публично", -22000, 10, "negotiation", "care", "Компенсировал ошибку и показал ответственность. Минус 22 000 ₽, но доверие растёт."),
   ("Купить хвалебные отзывы", -42000, -22, "growth", "impulsive", "Накрутку заметили. Бюджет 42 000 ₽ пропал, а аудитория перестала верить отзывам."),
   ("Удалить жалобу и молчать", -68000, -16, "turnaround", "avoid", "История разгорелась сильнее: отмены и возвраты обошлись в 68 000 ₽.")]),
 ("Крупный клиент просит срочный заказ", " Большой заказ может удвоить выручку, но срок нереалистичен. Что будете делать?",
  [("Предложить пилот и честный срок", -15000, 7, "plan", "care", "Согласовал пилот. Подготовка стоила 15 000 ₽, зато не сорвал обещание."),
   ("Согласиться на всё без расчёта", -110000, -15, "plan", "impulsive", "Не вывезли объём: штрафы и переделки — 110 000 ₽."),
   ("Сразу отказаться", 0, -2, "negotiation", "avoid", "Денег не потерял, но упустил шанс проверить новые возможности.")])
]
COURSE_V8 = {
 "growth": ("Продвижение бизнеса: маркетинговые инструменты для роста продаж", "https://kurs.alfabank.ru/courses/prodvizhenie-biznesa-marketingovye-instrumenty-dlya-rosta-prodazh/"),
 "plan": ("Бизнес-план: от цели к результату", "https://kurs.alfabank.ru/courses/biznes-plan-ot-celi-k-rezultatu/"),
 "negotiation": ("Искусство переговоров", "https://kurs.alfabank.ru/courses/iskusstvo-peregovorov/"),
 "turnaround": ("Перезагрузи свой бизнес", "https://kurs.alfabank.ru/courses/prakticheskij-intensiv-perezagruzi-svoj-biznes-s-alfa-bankom/"),
 "ai": ("ИИ-решения для бизнеса", "https://kurs.alfabank.ru/courses/ii-resheniya-dlya-biznesa-prakticheskij-intensiv/"),
 "agents": ("Автоматизация бизнеса: ИИ-агент за 2 недели", "https://kurs.alfabank.ru/courses/avtomatizaciya-biznesa-ii-agent-za-2-nedeli/"),
 "tax": ("Налоговый учёт на УСН без штрафов и ошибок", "https://kurs.alfabank.ru/courses/nalogovyj-uchyot-na-usn-bez-shtrafov-i-oshibok/"),
 "marketplace": ("УСН на маркетплейсах", "https://kurs.alfabank.ru/courses/usn-na-marketplejsah-osobennosti-nalogovogo-uchyota/"),
 "ved": ("ВЭД-2026", "https://kurs.alfabank.ru/courses/vehd-2026-chto-izmenitsya-v-zakonah-i-kak-dejstvovat-biznesu/"),
 "imports": ("Альфа-импортёры", "https://kurs.alfabank.ru/courses/alfa-importyory-ot-idei-do-strategii-2-potok/"),
 "master": ("Мастерская искусственного интеллекта", "https://kurs.alfabank.ru/courses/masterskaya-iskusstvennogo-intellekta-instrumenty-dlya-biznesa/"),
 "backend": ("Безопасная разработка Backend", "https://kurs.alfabank.ru/courses/bezopasnaya-razrabotka-backend/"),
 "aifund": ("Искусственный интеллект в малом бизнесе: теория и практика", "https://kurs.alfabank.ru/courses/iskusstvennyj-intellekt-v-malom-biznese-teoriya-i-praktika/"),
 "aifund2": ("Искусственный интеллект в малом бизнесе: теория и практика — II", "https://kurs.alfabank.ru/courses/iskusstvennyj-intellekt-v-malom-biznese-teoriya-i-praktika2/"),
}
def event_v8(g):
    return SURPRISES[g["seed"] % len(SURPRISES)]


def profile_v8(g):
    """Multi-turn weighted profile: six management decisions dominate crisis response."""
    h = g["history"]
    scores = {"finance":0,"growth":0,"customers":0,"team":0,"strategy":0,"risk":0,"resilience":0}
    for item in h:
        dimension = item.get("dimension", "strategy")
        turn_weight = 1 if item["stage"] == 7 else 2
        scores[dimension] = scores.get(dimension, 0) + (turn_weight if not item.get("risky") else -2*turn_weight)
    risk_count = sum(x.get("risky",False) for x in h[:6])
    if risk_count >= 2:
        return ("Азартный ускоритель", "Вы умеете действовать быстро и не боитесь запусков.",
                f"Вы выбрали {risk_count} рискованных решений. Оценивайте сценарий потерь до каждой крупной ставки.",
                ["plan","turnaround"])
    strongest = max(("finance","growth","customers","team","strategy"), key=lambda k:scores[k])
    mapping = {
      "finance": ("Хранитель экономики", "Вы следите за ценой решений и денежным запасом.",
                  "Добавьте тесты спроса и не путайте прибыль с деньгами на счёте.",["plan","tax"]),
      "growth": ("Драйвер роста", "Вы пробуете новые способы находить покупателей.",
                 "Сопоставляйте рекламные расходы с маржой и пропускной способностью.",["growth","ai"]),
      "customers": ("Клиентоцентричный лидер", "Вы инвестируете в качество и доверие.",
                    "Проверьте, окупаются ли сервисные инициативы повторными заказами.",["negotiation","growth"]),
      "team": ("Системный управленец", "Вы думаете о процессах и возможностях команды.",
               "Ставьте измеримые цели автоматизации, чтобы система помогала росту.",["agents","master"]),
      "strategy": ("Архитектор бизнеса", "Вы выбираете стратегию и оцениваете разные пути.",
                   "Переводите гипотезы в короткие тесты и финансовые планы.",["plan","ai"]),
    }
    title,strong,develop,courses = mapping[strongest]
    crisis = h[-1] if len(h) == 7 else None
    if crisis and crisis.get("risky"):
        develop += " В кризисе вы выбрали рискованный ход — продумайте альтернативы заранее."
    return title,strong,develop,courses

COURSE_TOPICS_V8 = {
  "growth": ("growth","aifund","ai"),
  "customers": ("negotiation","growth"),
  "finance": ("plan","tax","turnaround"),
  "team": ("agents","master","ai"),
  "strategy": ("plan","ai","aifund2"),
  "risk": ("turnaround","plan"),
  "resilience": ("negotiation","plan"),
  "marketing": ("growth","ai"),
  "service": ("negotiation","growth"),
  "money": ("plan","turnaround"),
  "start": ("plan","aifund"),
}
INDUSTRY_COURSES_V8 = {
 "shop": ["marketplace","tax"],
 "tech": ["backend","agents"],
 "saas": ["agents","backend"],
 "it": ["backend","ai"],
 "import": ["ved","imports"],
 "logistics": ["ved","imports"],
}
def picks_v8(g):
    """Rank learning resources by actual weaknesses, chosen approach and industry."""
    points = {}
    why = {}
    def add(key, weight, reason):
        if key not in COURSE_V8:
            return
        points[key] = points.get(key,0)+weight
        why.setdefault(key,reason)
    for item in g["history"]:
        dim = item.get("dimension",item.get("topic","strategy"))
        if item.get("risky"):
            for key in COURSE_TOPICS_V8.get(dim,("plan","turnaround")):
                add(key,5,"Поможет разобрать рискованное решение и снизить цену следующей ошибки")
        else:
            keys=COURSE_TOPICS_V8.get(dim,("plan",))
            add(keys[0],2,"Развивает направление, которое вы выбрали в игре")
    if g["cash"] < g["capital"]*.35 or g.get("debt",0):
        add("turnaround",9,"Вы потеряли финансовый запас или привлекли заёмные средства")
        add("plan",6,"Нужен финансовый сценарий и расчёт точек риска")
    for key in INDUSTRY_COURSES_V8.get(g["business"],[]):
        add(key,4,"Связано со спецификой выбранного бизнеса")
    for key in profile_v8(g)[3]:
        add(key,3,"Подходит вашему управленческому профилю")
    ordered=sorted(points,key=lambda k:(-points[k],k))
    g["_recommend_reasons"] = why
    return ordered[:3]

def visual_v8(g):
    """Readable compact snapshot when graphics are not available."""
    m=g.get("monthly",[])
    cash=g["cash"]; start=max(1,g["capital"])
    bar=lambda v: ""*max(0,min(10,int(v*10)))+""*max(0,10-max(0,min(10,int(v*10))))
    reserve=bar(max(0,cash)/start)
    trust=bar(g["trust"]/95)
    if not m:
        return f" Запас денег  {reserve}\n Доверие       {trust}"
    values=[x["profit"] for x in m]
    lo,hi=min(values),max(values)
    graph="".join("▁▂▃▄▅▆▇█"[min(7,int((v-lo)*7/(hi-lo)))] if hi>lo else "▄" for v in values)
    last=m[-1]
    return (f" <b>Пульс бизнеса</b>\n"
            f" Денежный запас {reserve}\n"
            f" Доверие              {trust}\n"
            f" Прибыль 1–{len(m)} мес.: {graph}\n"
            f"{'' if last['profit']>=0 else ''} За месяц: {rub(last['profit'])} · "
            f"Заказов: {last['orders']}/{last['demand']}")

# Fourth options are intentionally attractive shortcuts with measurable downside.
RISK_CHOICES = [
    ("Запустить сразу три продукта без тестов", "Ставка на всё: расширение ассортимента, запуск и маркетинг разом. Риск кассового разрыва.",
     125000, -7, "plan", "Сразу три направления вместо проверки одного: списано 125 000 ₽ на спешные запуски. Команда распылилась, спрос остался под вопросом."),
    ("Снизить цену ниже себестоимости ради охвата", "Громкая акция привлечёт покупателей, но каждый заказ станет убыточным.",
     18000, -9, "plan", "Вы купили быстрый интерес за 18 000 ₽, а цена опустилась ниже прямых затрат. Теперь каждый новый заказ увеличивает убыток."),
    ("Игнорировать претензии и гнать новые продажи", "Проблемы сервиса скрыты, пока реклама работает.",
     47000, -18, "negotiation", "Вы не решили проблему клиентов. Возвравы и компенсации стоили 47 000 ₽, доверие заметно упало."),
    ("Залить весь бюджет в рекламу без проверки воронки", "Много трафика сегодня — необязательно много прибыльных заказов завтра.",
     135000, -7, "growth", "135 000 ₽ ушли на рекламный всплеск без проверки мощностей. Заказы появились, но часть потеряна из-за перегрузки."),
    ("Сократить команду на пике заказов", "Сиюминутная экономия за счёт скорости и качества исполнения.",
     38000, -21, "agents", "Экономия на людях обернулась 38 000 ₽ компенсаций и проваленными сроками. Мощность бизнеса снизилась."),
    ("Занять максимум и удвоить рекламу без модели окупаемости", "Быстрые деньги и рост, но выплаты останутся даже при падении спроса.",
     115000, -11, "turnaround", "Вы взяли на себя новые обязательства и срочно потратили 115 000 ₽. Спрос вырос слабее ожиданий, а долг никуда не делся."),
]
GOOD_STRATEGY = {
    0: [("strategy","product"),("strategy","test"),("strategy","niche")],
    1: [("finance","price_test"),("finance","unit_economics"),("strategy","value")],
    2: [("customers","service"),("customers","retention"),("growth","discount")],
    3: [("growth","ads"),("growth","partnership"),("customers","retention")],
    4: [("team","hiring"),("team","automation"),("finance","lean")],
    5: [("growth","scale"),("finance","margin"),("finance","credit"),("strategy","steady")],
}
def decision_dimensions(step, index):
    if step == 6:
        return ("resilience", "care" if index == 0 else "impulse" if index == 1 else "avoid")
    if index >= len(GOOD_STRATEGY[step]):
        return ("risk", "impulse" if step != 2 else "avoid")
    return GOOD_STRATEGY[step][index]

def decision_learning(g, history_item):
    """Explain intent, observed impact and a useful next-step hypothesis."""
    stage = history_item["stage"]
    label = history_item["choice"]
    category = history_item.get("dimension","strategy")
    if history_item.get("risky"):
        return ("Почему сработало плохо: вы выбрали быстрый эффект без проверки последствий. "
                "Текущая стоимость ошибки видна в резервах, а потеря доверия может сократить и будущие заказы. "
                "В следующий раз сначала оцените худший сценарий и протестируйте решение на малом объёме.")
    guidance = {
      "strategy":"Сильная гипотеза начинается с проверки спроса: кто купит продукт и почему именно сейчас?",
      "finance":"Полезно смотреть не только на оборот, но и на маржу заказа, постоянные расходы и денежный запас.",
      "customers":"Реакция клиента влияет на повторные покупки: сервис и доверие имеют отложенный эффект.",
      "growth":"Проверяйте не только количество лидов, но и то, успевает ли бизнес обслужить дополнительный спрос.",
      "team":"Люди и процессы увеличивают мощность, но требуют ресурсов и времени на адаптацию.",
      "resilience":"Кризис показывает, как вы действуете под давлением: сохраняете доверие или покупаете скорость любой ценой.",
    }
    return guidance.get(category, "Оцените последствия решения и выберите одну метрику для проверки гипотезы.")


def graphic_v8(g):
    """PNG scoreboard; generated locally without external API or stored personal data."""
    W,H=960,560
    im=Image.new("RGB",(W,H),"#12151b")
    d=ImageDraw.Draw(im)
    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    def font(sz):
        try: return ImageFont.truetype(font_path,sz)
        except OSError: return ImageFont.load_default()
    regular,bold,large=font(24),font(30),font(45)
    d.rounded_rectangle((26,26,W-26,H-26),radius=30,fill="#20242d")
    d.text((58,48),"Альфа-Курс. Бизнес-симулятор",font=regular,fill="#c4c9d5")
    d.text((58,96),f"Бизнес · {sector(g)['name']}",font=bold,fill="#ffffff")
    d.line((58,162,900,162),fill="#464b58",width=2)
    d.text((58,188),"Деньги на счёте",font=regular,fill="#b8c0ce")
    d.text((58,228),rub(g["cash"]),font=large,fill="#ffffff" if g["cash"]>=0 else "#ff767b")
    d.text((520,188),"Доверие клиентов",font=regular,fill="#b8c0ce")
    d.text((520,240),f"{g['trust']} / 95",font=large,fill="#ffffff")
    m=g.get("monthly",[])
    d.text((58,355),"Прибыль по месяцам",font=regular,fill="#c4c9d5")
    if m:
        vals=[x["profit"] for x in m]
        scale=max(1,max(abs(x) for x in vals))
        mid=465
        d.line((70,mid,897,mid),fill="#707783",width=2)
        for j,p in enumerate(vals):
            x=95+j*155
            h=max(3,int(abs(p)/scale*54))
            rect=(x,mid-h,x+70,mid) if p>=0 else (x,mid,x+70,mid+h)
            d.rounded_rectangle(rect,radius=7,fill="#60d6a3" if p>=0 else "#ff676c")
            d.text((x+20,529),str(j+1),font=regular,fill="#dfe4ed")
    else:
        d.text((58,423),"Первые продажи ещё впереди",font=regular,fill="#e5e9f0")
    bio=io.BytesIO()
    im.save(bio,format="PNG",optimize=True)
    bio.seek(0)
    bio.name="business_dashboard.png"
    return bio

def concise_feedback_v10(g):
    """One narrative result and up to two numbers. Full accounting stays in /stats."""
    h = g["history"][-1]
    note = str(h.get("consequence", "")).splitlines()[0].strip()
    if len(note) > 245:
        cut = note.rfind(". ", 0, 245)
        if cut > 100:
            note = note[:cut + 1]
    heading = f"<b>{esc(h['choice'])}</b>"
    if not g["monthly"]:
        return f"{heading}\n\n{esc(note)}\n\n💰 На счёте: {rub(g['cash'])}"
    m = g["monthly"][-1]
    previous = g["monthly"][-2] if len(g["monthly"]) > 1 else None
    if previous:
        delta = m["profit"] - previous["profit"]
        if delta > 0:
            trend = f"на {rub(delta)} больше прошлого месяца"
        elif delta < 0:
            trend = f"на {rub(abs(delta))} меньше прошлого месяца"
        else:
            trend = "без изменений к прошлому месяцу"
        result = f"📊 Прибыль за месяц: {rub(m['profit'])} ({trend})."
    else:
        result = f"📊 Первый месяц: {m['orders']} продаж, прибыль {rub(m['profit'])}."
    lost = m.get("lost", 0)
    if lost:
        result += f"\nНе удалось выполнить {lost} заказов из-за ограничения мощности."
    return f"{heading}\n\n{esc(note)}\n\n{result}\n\nПодробности — /stats"


def suggested_course_v10(g):
    """Select one course tied to the most tangible weak decision."""
    reasons = personal_review_v11(g)[2]
    key = reasons[0][0] if reasons else "plan"
    if key not in COURSE_V8:
        key = "plan"
    return COURSE_V8[key]


def final_page_v10(g, page):
    status, lead, _ = final_status_v9(g)
    strength, weakness, _ = personal_review_v11(g)
    if page == "result":
        total = sum(m["profit"] for m in g["monthly"]) - g.get("crisis_expense", 0)
        style = profile_v8(g)[0]
        return (
            f"🏁 <b>{esc(sector(g)['name'])} · Итоги пяти месяцев</b>\n\n"
            f"<b>{esc(status)}</b>\n"
            f"💰 Результат: {rub(total)}\n"
            f"🧭 Стиль управления: {esc(style)}\n\n"
            "Это результат учебной модели, а не прогноз для реального бизнеса.\n"
            "Перешлите результат другу и сравните решения."
        )
    if page == "lesson":
        return (
            "🎯 <b>Главный вывод из ваших решений</b>\n\n"
            f"{esc(weakness)}\n\n"
            f"<b>Что получилось:</b>\n{esc(strength)}\n\n"
            "Полная история решений — /profile."
        )
    if page == "course":
        course_name, _ = suggested_course_v10(g)
        return (
            "📚 <b>Один следующий шаг</b>\n\n"
            f"По вашим решениям рекомендуем курс <b>«{esc(course_name)}»</b>.\n\n"
            "Промокод <code>Симулятор</code> даёт скидку 20% на платный "
            "контент Альфа-Курса. Проверьте применение скидки перед оплатой."
        )
    raise ValueError("Неизвестный экран финала")


def final_keyboard_v10(g, page, bot_username=None):
    if page == "result":
        buttons = [[InlineKeyboardButton("Разобрать мои решения", callback_data="end:lesson")]]
        if bot_username:
            text_to_share = (
                f"Я прошёл бизнес-симулятор Альфа-Курса: "
                f"{final_status_v9(g)[0]}. А какой результат будет у вас?"
            )
            url = "https://t.me/share/url?" + urlencode({
                "url": f"https://t.me/{bot_username}",
                "text": text_to_share,
            })
            buttons.append([InlineKeyboardButton("Поделиться результатом", url=url)])
        return InlineKeyboardMarkup(buttons)
    if page == "lesson":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("Моя рекомендация", callback_data="end:course")],
            [InlineKeyboardButton("К результату", callback_data="end:result")],
        ])
    _, url = suggested_course_v10(g)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Перейти к курсу", url=tracked_url(url, g))],
        [InlineKeyboardButton("К моему результату", callback_data="end:result")],
        [InlineKeyboardButton("Сыграть заново", callback_data="reset")],
    ])


def final_messages_v8(g):
    """Compatible export for tests and editorial review."""
    return [final_page_v10(g, name) for name in ("result", "lesson", "course")]

def load_games():
    try:
        if SAVE.exists():
            data = json.loads(SAVE.read_text(encoding="utf-8"))
            return {int(k): v for k, v in data.items() if v.get("version")==VERSION and ((v.get("business")=="coffee" and v.get("coffee_story_version")==4) or (v.get("business") in industry_model.SCENARIOS and v.get("industry_story_version")==industry_model.MODEL_VERSION))}
    except Exception:
        LOG.exception("Cannot read saved games")
    return {}


def save_games(games):
    tmp = SAVE.with_suffix(".tmp")
    tmp.write_text(json.dumps({str(k): v for k, v in games.items()}, ensure_ascii=True, indent=2), encoding="utf-8")
    tmp.replace(SAVE)


def case_intro(g):
    """Explain the goal and the initial cash without a financial wall of text."""
    name = sector(g)["name"]
    return (
        f"<b>Ваш бизнес — {esc(name)}</b>\n\n"
        f"<b>Деньги на старте:</b> {rub(g['capital'])}\n"
        f"<b>Расходы в месяц:</b> {rub(g['fixed'])}\n\n"
        "Ваша задача — развивать дело и сохранить деньги на следующие месяцы. "
        "После каждого решения покажем, к чему оно привело.\n\n"
        "Все цифры учебные. Подробные расчёты — /stats."
    )

async def send_scene(message, g):
    await message.reply_text(scene_text(g), parse_mode=ParseMode.HTML, reply_markup=choice_keyboard(g), disable_web_page_preview=True)


# ── Private Telegram admin dashboard (allow-list by user ID) ──
def is_admin(uid):
    ids = {x.strip() for x in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if x.strip()}
    return str(uid) in ids

def admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(" Общая статистика", callback_data="adm:summary")],
        [InlineKeyboardButton(" Бизнесы", callback_data="adm:business")],
        [InlineKeyboardButton(" Ответы игроков", callback_data="adm:choices")],
        [InlineKeyboardButton(" Итоги прохождений", callback_data="adm:results")],
        [InlineKeyboardButton(" Экспорт CSV", callback_data="adm:export")],
        [InlineKeyboardButton(" Обновить", callback_data="adm:home")],
    ])

def admin_dashboard(games, page="summary"):
    games = [g for g in games.values() if g.get("version")==VERSION]
    finished = [g for g in games if g.get("finished")]
    active = [g for g in games if not g.get("finished")]
    if page in ("home","summary"):
        stages=Counter(g["stage"]+1 for g in active)
        stages_label=", ".join(f"Шаг {k}: {v}" for k,v in sorted(stages.items())) or "—"
        return (
            " <b>Админка · Альфа-Курс</b>\n\n"
            f" Игроков в текущей базе: <b>{len(games)}</b>\n"
            f" Завершили: <b>{len(finished)}</b>\n"
            f" В процессе: <b>{len(active)}</b>\n"
            f" Доля завершивших: <b>{len(finished)/len(games)*100:.1f}%</b>\n" if games else
            " <b>Админка · Альфа-Курс</b>\n\nПока нет сохранённых партий."
        ) + (f"\nАктивные по этапам: {stages_label}" if games else "") + (
            "\n\n<i>Учтены только последние сохранённые партии, не вся история использования.</i>"
        )
    if page=="business":
        counts=Counter(g.get("business","?") for g in games)
        rows=[f"• {esc(BUSINESSES.get(k,{}).get('name',k))}: {n}" for k,n in counts.most_common()]
        return " <b>Выбор бизнеса</b>\n\n"+("\n".join(rows) or "Пока нет данных.")
    if page=="results":
        statuses=Counter(final_status_v9(g)[0] for g in finished)
        rows=[f"• {esc(k)}: {v}" for k,v in statuses.most_common()]
        return " <b>Результаты завершённых игр</b>\n\n"+("\n".join(rows) or "Нет завершённых прохождений.")
    if page=="choices":
        blocks=[]
        for stage in range(1,ROUNDS+1):
            choices=Counter(h.get("choice","?") for g in games for h in g.get("history",[]) if h.get("stage")==stage)
            parts=[f"• {esc(k[:55])}: {n}" for k,n in choices.most_common(5)]
            blocks.append(f"<b>Решение {stage}</b>\n"+("\n".join(parts) if parts else "Нет ответов"))
        return " <b>Популярные решения</b>\n\n"+"\n\n".join(blocks)
    return "Админка"

def admin_csv(games):
    output=io.StringIO()
    writer=csv.writer(output)
    writer.writerow(["user_id","business","experience","stage","finished","outcome","cash_rub",
                     "debt_rub","trust","profit_rub","choices"])
    for uid,g in sorted(games.items(),key=lambda x:str(x[0])):
        if g.get("version")!=VERSION: continue
        outcome=final_status_v9(g)[0] if g.get("finished") else ""
        profit=sum(m.get("profit",0) for m in g.get("monthly",[]))-g.get("crisis_expense",0)
        steps=" | ".join(h.get("choice","") for h in g.get("history",[]))
        writer.writerow([uid,g.get("business"),g.get("experience"),g.get("stage"),
                         g.get("finished"),outcome,g.get("cash"),g.get("debt"),
                         g.get("trust"),profit,steps])
    data=io.BytesIO(("﻿"+output.getvalue()).encode("utf-8"))
    data.name="alfa_simulator_admin.csv"
    data.seek(0)
    return data

async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"Telegram ID: <code>{update.effective_user.id}</code>\n"
        "Для доступа администратора добавьте этот ID в ADMIN_TELEGRAM_IDS в настройках Render.",
        parse_mode=ParseMode.HTML)

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return await update.effective_message.reply_text(
            "Для этой команды нужны права администратора. Узнать свой Telegram ID — /myid.")
    await update.effective_message.reply_text(
        admin_dashboard(context.application.bot_data["games"]),
        parse_mode=ParseMode.HTML,
        reply_markup=admin_keyboard(),
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    games = context.application.bot_data["games"]
    existing = games.get(update.effective_user.id)
    if existing and not existing.get("finished"):
        buttons = InlineKeyboardMarkup([
            [InlineKeyboardButton(" Продолжить", callback_data="continue")],
            [InlineKeyboardButton(" Сыграть заново", callback_data="reset")],
        ])
        await update.effective_message.reply_text("У вас есть незавершённая игра. Продолжите её или начните новую.", reply_markup=buttons)
        return
    await welcome(update.effective_message)


async def welcome(message):
    """One-tap onboarding: the business is the only initial choice."""
    await message.reply_text(
        "<b>Бизнес-симулятор Альфа-Курса</b>\n\n"
        "Шесть решений, пять игровых месяцев и последствия, которые зависят от ваших действий.\n\n"
        "<b>Какой бизнес возьмёте под управление?</b>",
        parse_mode=ParseMode.HTML, reply_markup=industry_keyboard()
    )

async def newgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await welcome(update.effective_message)


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    g = context.application.bot_data["games"].get(update.effective_user.id)
    if not g:
        return await update.effective_message.reply_text("Партия ещё не началась. Напишите /start")
    await update.effective_message.reply_text(report_text(g), parse_mode=ParseMode.HTML)


def report_text(g):
    if g["business"]=="coffee":
        return coffee_model.stats(g)
    if g["business"] in industry_model.SCENARIOS:
        return industry_model.stats(g)
    if not g["monthly"]:
        return f"{sector(g)['icon']} <b>{esc(sector(g)['name'])}</b>\n{short_status(g)}\n\nПервый месяц начнётся после выбора цены."
    m = g["monthly"][-1]
    total = sum(x["profit"] for x in g["monthly"]) - g.get("crisis_expense",0)
    return f"{sector(g)['icon']} <b>Отчёт компании</b>\n\n{mini_ledger(g, m)}\n\nНакопленная прибыль за {len(g['monthly'])} мес.: <b>{rub(total)}</b>\nДолг: {rub(g['debt'])}"


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    g = context.application.bot_data["games"].get(update.effective_user.id)
    if not g or not g["history"]:
        return await update.effective_message.reply_text("Истории решений пока нет. Начните с /start")
    lines = ["<b>История решений</b>"]
    for h in g["history"]:
        lines += ["", f"<b>{h['stage']}. {esc(h['choice'])}</b>", esc(h["consequence"])]
    await update.effective_message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "<b>Бизнес-симулятор Альфа-Курса</b>\n\n"
        "/start — начать игру или продолжить\n"
        "/newgame — начать другую историю\n"
        "/stats — посмотреть доходы и расходы\n"
        "/profile — посмотреть свои решения\n\n"
        "В игре шесть решений. Вы увидите, как выбор влияет на продажи, расходы "
        "и деньги на счёте. В конце сравним результаты и предложим курсы "
        "по тем вопросам, которые возникли в вашей истории.",
        parse_mode=ParseMode.HTML)


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data or ""
    try:
        await q.answer()
    except BadRequest as exc:
        if "query is too old" in str(exc).lower() or "query id is invalid" in str(exc).lower():
            LOG.warning("Ignoring expired button press; ask user to send /start")
            return
        raise
    games = context.application.bot_data["games"]
    uid = q.from_user.id
    g = games.get(uid)
    if data.startswith("adm:"):
        if not is_admin(uid):
            return await q.message.reply_text("Для этого действия нужны права администратора.")
        page = data.split(":",1)[1]
        if page=="export":
            await q.message.reply_document(document=admin_csv(games), caption="В файле только текущие сохранённые игры, без полной истории.")
        else:
            await q.message.reply_text(admin_dashboard(games,page), parse_mode=ParseMode.HTML,
                                       reply_markup=admin_keyboard())
        return
    if data == "reset":
        await welcome(q.message)
    elif data.startswith("mode:"):
        mode = data.split(":", 1)[1]
        if mode not in ("new", "owner"):
            return
        context.user_data["experience"] = mode
        await q.message.reply_text("Выберите бизнес. У каждого свои цены, расходы и возможное число продаж.", reply_markup=industry_keyboard())
    elif data.startswith("biz:"):
        key = data.split(":", 1)[1]
        if key not in BUSINESSES:
            return
        mode = context.user_data.get("experience", "new")
        g = create_game(uid, mode, key)
        games[uid] = g
        save_games(games)
        await q.message.reply_text(case_intro(g), parse_mode=ParseMode.HTML)
        await send_scene(q.message, g)
    elif data == "continue":
        if g and not g["finished"]:
            await send_scene(q.message, g)
        else:
            await welcome(q.message)
    elif data == "report":
        await q.message.reply_text(report_text(g), parse_mode=ParseMode.HTML) if g else await q.message.reply_text("Начните /start")
    elif data.startswith("end:"):
        if not g or not g.get("finished"):
            return await q.message.reply_text("Сначала завершите игру.")
        page = data.split(":", 1)[1]
        if page not in ("result", "lesson", "course"):
            return
        username = None
        if page == "result":
            try:
                username = (await context.bot.get_me()).username
            except Exception:
                LOG.warning("Share-link username unavailable")
        await q.message.reply_text(
            final_page_v10(g, page),
            parse_mode=ParseMode.HTML,
            reply_markup=final_keyboard_v10(g, page, username),
            disable_web_page_preview=True,
        )
    elif data == "promo":
        await q.message.reply_text(
            f"<b>Скидка 20% по промокоду <code>{PROMO}</code></b>\n\n"
            "Промокод подходит для платного контента Альфа-Курса, включая подписку Курс+. "
            "Он добавлен в ссылки на курсы и подписку. Проверьте сумму скидки перед оплатой.",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Курсы Альфа-Курса", url=tracked_url(CATALOG, g))],
                [InlineKeyboardButton("Подписка Курс+", url=tracked_url(PLUS, g))],
            ]),
        )
    elif data.startswith("act:"):
        if not g or g["finished"]:
            return await q.message.reply_text("Эта игра завершена. Чтобы начать новую, отправьте /newgame.")
        try:
            fields=data.split(":")
            if len(fields) not in (3,4):
                return
            _, stage_s, ix_s = fields[:3]
            stage, ix = int(stage_s), int(ix_s)
            if g["business"] in BUSINESSES:
                if len(fields)!=4 or fields[3]!=str(g["seed"]):
                    return await q.message.reply_text(
                        "Эта кнопка относится к другой игре. Откройте актуальную игру командой /start.")
        except (ValueError, TypeError):
            return
        if stage != g["stage"]:
            return await q.message.reply_text("Вы уже сделали этот выбор. Выберите действие в последнем сообщении игры.")
        choices = stage_choices(g)
        if not 0 <= ix < len(choices):
            return
        try:
            await q.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass
        apply_action(g, ix)
        save_games(games)
        outcome = concise_feedback_v10(g)
        LOG.info("funnel_v10: industry=%s stage=%s finished=%s", g["business"], g["stage"], g["finished"])
        if g["finished"]:
            await q.message.reply_text(outcome, parse_mode=ParseMode.HTML)
            try:
                username = (await context.bot.get_me()).username
            except Exception:
                username = None
            await q.message.reply_text(
                final_page_v10(g, "result"),
                parse_mode=ParseMode.HTML,
                reply_markup=final_keyboard_v10(g, "result", username),
                disable_web_page_preview=True,
            )
        else:
            await q.message.reply_text(outcome, parse_mode=ParseMode.HTML)
            if g["business"] not in BUSINESSES and g["stage"] in (2,4):
                await q.message.reply_photo(photo=graphic_v8(g), caption="Как меняется прибыль")
            await send_scene(q.message, g)


def start_health_server():
    """Health endpoint required for Render Web Service."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path in ("/", "/health") else 404)
            self.end_headers()
            self.wfile.write(b"ok" if self.path in ("/", "/health") else b"not found")

        def log_message(self, format, *args):
            return

    port = int(os.getenv("PORT", "10000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


def deepcheck_v9():
    """Check six decisions, all businesses, outcomes and message limits."""
    runs = 0
    statuses = set()
    for industry in BUSINESSES:
        for seed in range(10):
            for experience in ("new","owner"):
                g=create_game(0,experience,industry)
                g["seed"]=seed
                for stage in range(ROUNDS):
                    assert g["stage"]==stage
                    msg=scene_text(g)
                    assert "Эпизод" in msg and "/6" in msg
                    choices=stage_choices(g)
                    assert len(choices)>=3 and all(not info for _,info in choices)
                    apply_action(g,seed % len(choices))
                assert g["finished"] and len(g["history"])==6 and len(g["monthly"])==5
                assert g["history"][3]["dimension"]=="resilience"
                assert picks_v8(g)
                assert all(len(x)<4096 for x in final_messages_v8(g))
                assert graphic_v8(g).getbuffer().nbytes>3000
                statuses.add(final_status_v9(g)[0])
                runs+=1
    LOG.info("MVP v9 smokecheck passed: %d full games; outcomes: %s",runs,sorted(statuses))




def audit_coffee_full():
    # Audit all six decisions and all pricing/crisis/staffing/marketing branches.
    for pid in range(3):
        for pricing in range(4):
            for service in range(4):
                for crisis in range(3):
                    for staffing in range(4):
                        for marketing in range(5):
                            game=create_game(0,"new","coffee")
                            for step,ix in enumerate((pid,pricing,service,crisis,staffing,marketing)):
                                title=scene(game)[1]
                                assert title.endswith("?")
                                label=stage_choices(game)[ix][0]
                                apply_action(game,ix)
                                assert game["history"][-1]["choice"]==label
                                assert coffee_model.reconcile(game)
                            assert game["finished"] and len(game["monthly"])==5
                            assert all(len(p)<4096 for p in final_messages_v8(game))
    LOG.info("Coffee model audit passed: all 2880 combinations reconcile.")

def smokecheck_v8():
    """Fast startup checks: all eight sectors, costs, grammar, price and six-round paths."""
    for sector in BUSINESSES:
        for chosen in range(4 if sector=="coffee" else 3):
            game=create_game(0,"new",sector)
            apply_action(game,1)
            prices=stage_choices(game)
            assert len(prices)==(4 if sector=="coffee" else 3)
            label=prices[chosen][0]
            apply_action(game,chosen)
            assert game["history"][-1]["choice"]==label
            assert rub(game["price"]) in label
            assert rub(game["price"]) in game["history"][-1]["consequence"]
        for seed in range(12):
            game=create_game(0,"new",sector)
            for turn in range(ROUNDS):
                title=scene(game)[1]
                options=stage_choices(game)
                preview=scene_text(game)
                assert title.endswith("?") and 3<=len(options)<=5
                assert all(label and not hint for label,hint in options)
                assert len(preview)<600,(sector,turn,len(preview))
                index=(seed+turn*3)%len(options)
                label=options[index][0]
                apply_action(game,index)
                assert game["history"][-1]["choice"]==label
                assert (coffee_model.reconcile(game) if sector=="coffee" else industry_model.reconcile(game))
                if sector=="coffee":
                    feedback=coffee_model.story_feedback(game)
                else:
                    feedback=industry_model.story_feedback(game)
                assert len(feedback)<750,(sector,turn,len(feedback))
            assert game["finished"] and len(game["monthly"])==5
            assert all(len(part)<4096 for part in final_messages_v8(game))
            assert graphic_v8(game).getbuffer().nbytes>2000
    coffee=create_game(0,"new","coffee")
    assert "Деньги на старте" in case_intro(coffee)
    apply_action(coffee,1)  # "Кофе + завтрак"
    apply_action(coffee,1)  # 390 рублей
    first=coffee["monthly"][-1]
    assert first["price"]==390 and first["cogs_per"]==150
    assert first["orders"]==620
    assert first["revenue"]-first["variable"]==148800
    assert first["profit"]==148800-145000==3800
    apply_action(coffee,1)  # клуб: +10 потенциальных заказов в день
    second=coffee["monthly"][-1]
    assert second["demand_extra"]==240
    assert second["orders"]>first["orders"]
    assert second["profit"]>first["profit"]
    assert coffee["cash"]==coffee["capital"]-coffee["investments"]+sum(m["profit"] for m in coffee["monthly"])
    for sector in BUSINESSES:
        test=create_game(0,"new",sector)
        for choice in (1,1,1,1,1,2):
            apply_action(test,choice)
        assert sum(row["profit"] for row in test["monthly"])-test["crisis_expense"]>0,sector
    for sector in BUSINESSES:
        playable=create_game(0,"new",sector)
        for ix in (1,1,1,1):
            apply_action(playable,ix)
        title=scene(playable)[1]
        assert "ответите" in title.lower(),(sector,title)
        choices=stage_choices(playable)
        assert len(choices)==4 and all("«" in c[0] for c in choices),sector
        before=playable["trust"]
        apply_action(playable,0)
        assert playable["history"][-1]["dimension"]=="customers",sector
        assert playable["trust"]>before,sector
        apply_action(playable,2)
        strong,weak,materials=personal_review_v11(playable)
        assert strong and weak and len(materials)==2
        assert any(h["choice"] in strong for h in playable["history"]) or "Вы проверили предложение" in strong
        assert materials[0][0]!=materials[1][0]
        assert all(len(part)<4096 for part in final_messages_v8(playable))
        assert playable["finished"]
        assert len(decision_signal_v11(playable))<180
        bad=create_game(0,"new",sector)
        for ix in (1,1,1,1):
            apply_action(bad,ix)
        trust=bad["trust"]
        apply_action(bad,3)
        assert bad["trust"]<trust,sector
        assert bad["history"][-1]["risky"],sector
        apply_action(bad,2)
        _,weak_bad,_=personal_review_v11(bad)
        assert bad["history"][4]["choice"] in weak_bad,sector
    LOG.info("Customer dialogue and decision-specific feedback passed for all eight industries.")
    LOG.info("Financial clarity checks passed: breakfast 148800 contribution vs 3800 profit; 10/day loyalty; growth results.")
    LOG.info("Eight-industry MVP check passed: 96 end-to-end games plus pricing cases.")

def audit_all_industries():
    """Deep combinatorial audit, only when RUN_FULL_SMOKECHECK=1."""
    for sector in industry_model.SCENARIOS:
        num=0
        for p in range(3):
            for price in range(3):
                for service in range(4):
                    for crisis in range(3):
                        for team in range(4):
                            for promotion in range(5):
                                game=create_game(0,"new",sector)
                                for index in (p,price,service,crisis,team,promotion):
                                    apply_action(game,index)
                                assert game["finished"] and len(game["monthly"])==5
                                assert industry_model.reconcile(game)
                                num+=1
        LOG.info("Sector %s: %d decision combinations reconciled",sector,num)




async def configure_commands(app):
    """Expose commands in Telegram's / menu; admin commands only in allowed chats."""
    commands = [
        BotCommand("start", "Начать или продолжить игру"),
        BotCommand("newgame", "Новая игра"),
        BotCommand("stats", "Финансы вашего бизнеса"),
        BotCommand("profile", "История решений"),
        BotCommand("help", "Правила и команды"),
        BotCommand("myid", "Узнать свой Telegram ID"),
    ]
    await app.bot.set_my_commands(commands)
    for admin_id in (x.strip() for x in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",")):
        if admin_id.isdigit():
            await app.bot.set_my_commands(
                commands + [BotCommand("admin", "Админка и статистика")],
                scope=BotCommandScopeChat(chat_id=int(admin_id)),
            )
    LOG.info("Telegram command menu configured")


def main():
    if not TOKEN:
        raise SystemExit("В .env нет TELEGRAM_BOT_TOKEN. Сохраните прежний файл .env с токеном.")
    smokecheck_v8()
    if os.getenv("RUN_FULL_SMOKECHECK") == "1":
        deepcheck_v9()
        audit_coffee_full()
        audit_all_industries()
    app = Application.builder().token(TOKEN).post_init(configure_commands).build()
    app.bot_data["games"] = load_games()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("newgame", newgame))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("profile", profile_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("myid", myid_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CallbackQueryHandler(callbacks))
    LOG.info("Starting Alfa Kurs Simulator v%d", VERSION)
    webhook_path = "telegram"
    public_base = os.getenv("WEBHOOK_BASE_URL", "https://alfa-kurs-business-simulator.onrender.com").rstrip("/")
    secret = hashlib.sha256(("alfa-webhook:" + TOKEN).encode("utf-8")).hexdigest()
    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.getenv("PORT", "10000")),
        url_path=webhook_path,
        webhook_url=f"{public_base}/{webhook_path}",
        secret_token=secret,
        allowed_updates=Update.ALL_TYPES,
        max_connections=1,
        drop_pending_updates=False,
    )


if __name__ == "__main__":
    main()
