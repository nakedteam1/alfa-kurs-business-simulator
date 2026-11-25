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
SAVE = Path(os.getenv("GAME_STATE_PATH", str(Path(__file__).with_name("simulator_v10_games.json"))))
VERSION = 10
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
 "negotiation": ("Искусство переговоров: учимся у Седы Каспаровой", "https://kurs.alfabank.ru/courses/iskusstvo-peregovorov/"),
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

def final_messages_v8(g):
    """Telegram's message limit is 4096 characters; return semantically safe chunks."""
    content=final_text(g)
    marker1="\n <b>История решений и последствия</b>"
    marker2="\n <b>Ваша персональная подборка</b>"
    if marker1 not in content or marker2 not in content:
        raise ValueError("Final sections are missing")
    head,after=content.split(marker1,1)
    _,tail=after.split(marker2,1)
    sections=[head]
    history=g["history"]
    for i in range(0,len(history),2):
        group=history[i:i+2]
        body=[" <b>Как вы принимали решения</b>"]
        for h in group:
            body.extend(("",f"<b>{h['stage']}. {esc(h['choice'])}</b>",
                         "↳ "+esc(h["consequence"]),
                         " "+esc(h.get("learning",""))))
        sections.append("\n".join(body))
    sections.append(" <b>Ваша персональная подборка</b>"+tail)
    if any(len(x)>4096 for x in sections):
        raise ValueError("One of the final summary sections exceeds Telegram limit")
    return sections

def sector(game):
    return BUSINESSES[game["business"]]


def create_game(uid, experience, industry):
    b = BUSINESSES[industry]
    return {
        "version": VERSION, "uid": uid, "experience": experience, "business": industry,
        "stage": 0, "capital": b["capital"], "cash": b["capital"], "debt": 0,
        "product": -1, "price": 0, "cogs": 0, "demand_factor": 1.0, "price_factor": 1.0,
        "capacity": b["capacity"], "fixed": b["fixed"], "trust": 56,
        "goodwill": 1.0, "retention": 1.0, "monthly": [], "history": [],
        "oneoff": 0, "month_marketing": 0, "month_boost": 1.0,
        "investments": 0, "last_explanation": "", "finished": False,
        "seed": random.randrange(1, 1000000000), "risk_flags": [], "crisis_impact": 0, "decision_scores": {}, "crisis_expense": 0,
    }


# Russian grammatical forms for counted business transactions.
UNIT_FORMS = {
    "coffee": ("чек", "чека", "чеков"),
    "shop": ("покупка", "покупки", "покупок"),
    "beauty": ("визит", "визита", "визитов"),
    "ecom": ("заказ", "заказа", "заказов"),
    "school": ("оплата", "оплаты", "оплат"),
    "agency": ("контракт", "контракта", "контрактов"),
    "food": ("доставка", "доставки", "доставок"),
    "app": ("оплата подписки", "оплаты подписки", "оплат подписки"),
}
SALE_QUESTION = {
    "coffee": "Сколько будет стоить кофе с выбранным предложением?",
    "shop": "Какую цену назначите за одну покупку?",
    "beauty": "Сколько будет стоить один визит?",
    "ecom": "Какую цену назначите за один заказ?",
    "school": "Сколько будет стоить обучение для одного ученика?",
    "agency": "Какую цену назначите за один контракт?",
    "food": "Сколько будет стоить один заказ еды?",
    "app": "Сколько будет стоить одна подписка?",
}
COST_UNIT = {
    "coffee": "чека", "shop": "покупки", "beauty": "визита", "ecom": "заказа",
    "school": "оплаты", "agency": "контракта", "food": "доставки", "app": "подписки",
}
def counted_units(g, count):
    n = abs(int(count))
    one, few, many = UNIT_FORMS[g["business"]]
    noun = one if n % 10 == 1 and n % 100 != 11 else (
        few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many)
    return f"{count} {noun}"


def product(game):
    return sector(game)["products"][game["product"]]


def add_history(game, choice, consequence, topic, money_change=0):
    game["history"].append({"stage": game["stage"] + 1, "choice": choice, "consequence": consequence,
                            "topic": topic, "immediate_cost": money_change})
    game["last_explanation"] = consequence
    hist = game["history"][-1]
    dim, trait = decision_dimensions(game["stage"], game.get("_choice_index", 0))
    hist["dimension"] = dim
    hist["trait"] = trait
    hist["risky"] = bool(game.get("_risky_turn", False))
    score = game.setdefault("decision_scores", {})
    score[dim] = score.get(dim, 0) + (1 if not hist["risky"] else -2)
    score[trait] = score.get(trait, 0) + (1 if not hist["risky"] else -2)
    hist["learning"] = decision_learning(game, hist)


def spend(game, amount, kind="expense"):
    # Capex is removed from cash but not the month's operating P&L.
    game["cash"] -= amount
    if kind == "investment":
        game["investments"] += amount
    elif kind == "expense":
        game["oneoff"] += amount  # Included in month P&L, not subtracted again from cash.


def apply_action(game, index):
    """Apply player decision (pure in-memory); only settle_month creates sales."""
    step = game["stage"]
    b = sector(game)
    game["_choice_index"] = index
    game["_risky_turn"] = False
    if step < 6 and index == len(GOOD_STRATEGY[step]):
        label, pitch, cost, trust_delta, lesson, consequence = RISK_CHOICES[step]
        if step == 0:
            p = b["products"][0]
            game["product"] = 0
            game["price"], game["cogs"] = p[1], p[2]
            game["demand_factor"] = p[3]
            spend(game, p[4], "investment")
        if step == 1:
            game["price"] = max(10, int(game["cogs"] * .83))
            game["price_factor"] = 1.7
        if step == 2:
            game["goodwill"] *= .82
        if step == 3:
            game["month_marketing"] = 135000
            game["month_boost"] = 1.42
        if step == 4:
            game["capacity"] = max(1, int(game["capacity"] * .55))
            game["fixed"] = max(20000, game["fixed"] - 12000)
        if step == 5:
            game["cash"] += 155000
            game["debt"] += 185000
            game["month_marketing"] = 115000
            game["month_boost"] = 1.18
            cost = 0  # Marketing is booked in the fifth month's P&L, not prepaid.
        if cost:
            spend(game, cost)
        game["trust"] = max(15, min(95, game["trust"] + trust_delta))
        game["_risky_turn"] = True
        game.setdefault("risk_flags", []).append("impulsive" if step != 2 else "avoid")
        add_history(game, label, consequence, lesson, cost)
        game["stage"] += 1
        if 2 <= game["stage"] <= 6:
            settle_month(game)
        return
    if step == 0:
        p = b["products"][index]
        game["product"] = index
        game["price"], game["cogs"] = p[1], p[2]
        game["demand_factor"] = p[3]
        spend(game, p[4], "investment")
        add_history(game, p[0], f"Вы вложили {rub(p[4])} в подготовку продукта. Теперь каждый оплаченный {b['customer']} приносит цену за вычетом себестоимости.", "start", p[4])
    elif step == 1:
        name, mult, demand_mult, explanation = PRICE_CHOICES[index]
        game["price"] = max(10, int(round(game["price"] * mult / 10)) * 10)
        game["price_factor"] = demand_mult
        add_history(game, name, explanation, "finance")
    elif step == 2:
        action = FEEDBACK_CHOICES[index][1]
        if action == "service":
            spend(game, 28000); game["trust"] += 13; game["goodwill"] *= 1.085
            explanation = "Вы потратили 28 000 ₽: доверие выросло, а эффект повторных рекомендаций останется в следующих месяцах."
            topic = "service"
        elif action == "loyalty":
            spend(game, 22000); game["trust"] += 6; game["retention"] *= 1.16
            explanation = "22 000 ₽ ушли на возвращаемость. Новые покупки появляются не сразу, но эффект работает и дальше."
            topic = "marketing"
        else:
            spend(game, 20000); game["price"] = max(10, int(round(game["price"] * .95 / 10)) * 10)
            game["goodwill"] *= 1.24; game["trust"] -= 2
            explanation = "Акция стоила 20 000 ₽, снизила цену и подняла интерес. Посмотрите, насколько выросла именно прибыль."
            topic = "finance"
        add_history(game, FEEDBACK_CHOICES[index][0], explanation, topic)
    elif step == 3:
        action = MARKETING_CHOICES[index][1]
        if action == "ads":
            game["month_marketing"] = 65000; game["month_boost"] = 1.42
            explanation = "Вы покупаете дополнительный спрос за 65 000 ₽. Если команда не вывезет заказы, часть вложения не окупится."
            topic = "marketing"
        elif action == "partner":
            game["month_marketing"] = 25000; game["month_boost"] = 1.20
            game["goodwill"] *= 1.055
            explanation = "Партнёрство стоит 25 000 ₽. Прирост умеренный, часть интереса сохранится на будущее."
            topic = "marketing"
        else:
            game["month_marketing"] = 18000; game["month_boost"] = 1.09
            game["trust"] += 5; game["retention"] *= 1.085
            explanation = "18 000 ₽ потрачены на действующих клиентов. Быстрый эффект невелик, но повторные заказы могут накопиться."
            topic = "service"
        add_history(game, MARKETING_CHOICES[index][0], explanation, topic)
    elif step == 4:
        action = CAPACITY_CHOICES[index][1]
        if action == "hire":
            spend(game, 25000); game["fixed"] += 46000; game["capacity"] = int(game["capacity"] * 1.42)
            explanation = "Найм и адаптация стоят 25 000 ₽. Мощность выросла, но постоянные расходы увеличились на 46 000 ₽ в месяц."
            topic = "team"
        elif action == "process":
            spend(game, 70000, "investment"); game["capacity"] = int(game["capacity"] * 1.25)
            game["fixed"] += 5000; game["trust"] += 4
            explanation = "Инвестиция 70 000 ₽ повысила пропускную способность. Постоянные расходы выросли всего на 5 000 ₽."
            topic = "team"
        else:
            spend(game, 8000); game["fixed"] = max(30000, game["fixed"] - 15000)
            game["capacity"] = max(1, int(game["capacity"] * .95))
            explanation = "Вы оптимизировали работу за 8 000 ₽. Постоянные расходы снизились на 15 000 ₽, но мощность немного сократилась."
            topic = "finance"
        add_history(game, CAPACITY_CHOICES[index][0], explanation, topic)
    elif step == 5:
        action = FINAL_CHOICES[index][1]
        if action == "grow":
            game["month_marketing"] = 85000; game["month_boost"] = 1.55
            explanation = "Вы вложили 85 000 ₽ в продвижение и попытались резко поднять продажи. Результат зависит от маржи и мощности."
            topic = "marketing"
        elif action == "margin":
            spend(game, 23000); game["cogs"] = max(1, int(round(game["cogs"] * .88)))
            game["month_boost"] = .99
            explanation = "За 23 000 ₽ вы улучшили закупки и процессы. Себестоимость заказа снизилась на 12%."
            topic = "finance"
        elif action == "loan":
            game["cash"] += 160000; game["debt"] += 176000
            game["month_marketing"] = 95000; game["month_boost"] = 1.64
            explanation = "Вы привлекли 160 000 ₽ и потратили 95 000 ₽ на рост. В будущем нужно вернуть 176 000 ₽: деньги на счёте — ещё не прибыль."
            topic = "money"
        else:
            game["month_marketing"] = 10000; game["month_boost"] = 1.07
            game["trust"] += 4
            explanation = "Вы сохранили запас и вложили 10 000 ₽ в точечные коммуникации. Рост спокойнее, зато риск меньше."
            topic = "finance"
        add_history(game, FINAL_CHOICES[index][0], explanation, topic)
    elif step == 6:
        option = event_v8(game)[2][index]
        label, delta, trust_change, topic, flag, explanation = option
        game["cash"] += delta
        game["crisis_impact"] = delta
        game["crisis_expense"] = max(0, -delta)
        if flag in ("impulsive","avoid"):
            game["_risky_turn"] = True
        game["trust"] += trust_change
        if flag in ("impulsive","avoid"): game.setdefault("risk_flags",[]).append(flag)
        add_history(game, label, explanation, topic, -delta)
    else:
        raise ValueError("Invalid stage")
    game["trust"] = max(15, min(95, game["trust"]))
    game["stage"] += 1
    if 2 <= game["stage"] <= 6:
        # Month 1 follows price decision; each following decision settles one more month.
        settle_month(game)
    if game["stage"] == ROUNDS:
        game["finished"] = True


def settle_month(game):
    b = sector(game)
    month_no = len(game["monthly"]) + 1
    rng = random.Random(game["seed"] + month_no * 8191)
    noise = rng.uniform(.96, 1.04)   # small controlled market variation
    market_trend = [1.00, 1.035, 1.07, 1.10, 1.13][month_no - 1]
    trust_factor = .78 + game["trust"] / 250.0
    expected = (b["demand"] * game["demand_factor"] * game["price_factor"]
                * game["goodwill"] * game["retention"] * trust_factor
                * market_trend * game["month_boost"] * noise)
    demand = max(0, int(round(expected)))
    orders = min(demand, game["capacity"])
    lost = max(0, demand - orders)
    revenue = orders * game["price"]
    variable = orders * game["cogs"]
    fixed = game["fixed"]
    marketing = game["month_marketing"]
    expense = game["oneoff"]
    profit = revenue - variable - fixed - marketing - expense
    # Expense was already debited at decision time, so cash receives operational movement minus nonprepaid expenses.
    game["cash"] += revenue - variable - fixed - marketing
    game["monthly"].append({
        "month": month_no, "demand": demand, "orders": orders, "lost": lost,
        "price": game["price"], "cogs_per": game["cogs"],
        "revenue": revenue, "variable": variable, "fixed": fixed,
        "marketing": marketing, "other_expenses": expense, "profit": profit,
        "cash_end": game["cash"], "trust_end": game["trust"],
        "unit_margin": game["price"]-game["cogs"], "capacity": game["capacity"],
    })
    # Actual capacity overload hurts recommendations NEXT month (delayed consequence).
    if demand and lost / demand > .10:
        game["trust"] = max(15, game["trust"] - min(9, 2 + round(22 * lost / demand)))
        game["goodwill"] *= .955
    elif orders and lost == 0:
        game["trust"] = min(95, game["trust"] + 2)
    game["month_boost"] = 1.0
    game["month_marketing"] = 0
    game["oneoff"] = 0
    return game["monthly"][-1]


def current_step(game):
    return game["stage"]


def stage_choices(game):
    s = current_step(game)
    if s == 0:
        base = [(p[0], f"Чек {rub(p[1])}; себестоимость {rub(p[2])}. {p[5]}") for p in sector(game)["products"]]
        return base + [(RISK_CHOICES[0][0], RISK_CHOICES[0][1])]
    if s == 1:
        return [(x[0], x[3]) for x in PRICE_CHOICES] + [(RISK_CHOICES[1][0], RISK_CHOICES[1][1])]
    if s == 2:
        return [(x[0], x[2]) for x in FEEDBACK_CHOICES] + [(RISK_CHOICES[2][0], RISK_CHOICES[2][1])]
    if s == 3:
        return [(x[0], x[2]) for x in MARKETING_CHOICES] + [(RISK_CHOICES[3][0], RISK_CHOICES[3][1])]
    if s == 4:
        return [(x[0], x[2]) for x in CAPACITY_CHOICES] + [(RISK_CHOICES[4][0], RISK_CHOICES[4][1])]
    if s == 5:
        return [(x[0], x[2]) for x in FINAL_CHOICES] + [(RISK_CHOICES[5][0], RISK_CHOICES[5][1])]
    if s == 6:
        return [(x[0], x[5]) for x in event_v8(game)[2]]
    return []


def mini_ledger(g, m):
    profit_label = "Прибыль" if m["profit"] >= 0 else "Убыток"
    return (f" <b>Деньги за месяц {m['month']}</b>\n"
            f"Продажи: {counted_units(g,m['orders'])} из {counted_units(g,m['demand'])} потенциальных"
            + (f" · упущено {m['lost']}" if m['lost'] else "") + "\n"
            f"Выручка: <b>{rub(m['revenue'])}</b> ({m['orders']} × {rub(m['price'])})\n"
            f"Себестоимость: −{rub(m['variable'])}\n"
            f"Постоянные расходы: −{rub(m['fixed'])}\n"
            f"Продвижение: −{rub(m['marketing'])}\n"
            f"Другие расходы: −{rub(m['other_expenses'])}\n"
            f"<b>{profit_label}: {rub(m['profit'])}</b>\n"
            f"На счёте: <b>{rub(m['cash_end'])}</b> (включая стартовый капитал, с учётом инвестиций и кредита)")


def consequence_of_month(g):
    m = g["monthly"][-1]
    if len(g["monthly"]) == 1:
        return ("Первый месяц: бизнес уже заработал больше, чем потратил на текущую работу. "
                if m["profit"] > 0 else "Первый месяц: на обычные расходы пока уходит больше, чем приходит. ")
    prev = g["monthly"][-2]
    rdelta = m["revenue"]-prev["revenue"]
    pdelta = m["profit"]-prev["profit"]
    verb = "увеличилась" if rdelta >= 0 else "сократилась"
    pverb = "выросла" if pdelta >= 0 else "снизилась"
    out = f"По сравнению с прошлым месяцем выручка {verb} на {rub(abs(rdelta))}, а прибыль {pverb} на {rub(abs(pdelta))}. "
    if m["lost"]:
        out += f"Вы не успели выполнить {m['lost']} потенциальных заказов — это ограничение мощности может повлиять на доверие позже."
    elif m["profit"] > 0 and pdelta > 0:
        out += "Компания движется в плюс, и у вас появляется больше свободы для следующего решения."
    return out


def short_status(g):
    if not g["monthly"]:
        return f"На счёте: <b>{rub(g['cash'])}</b>. Мощность: до {counted_units(g,g['capacity'])} в месяц."
    m = g["monthly"][-1]
    return (f" На счёте: <b>{rub(g['cash'])}</b> · Прибыль последнего месяца: <b>{rub(m['profit'])}</b>\n"
            f" Маржа одной продажи: <b>{rub(g['price']-g['cogs'])}</b> · Продажи: <b>{counted_units(g,m['orders'])}</b>\n"
            f" Доверие: <b>{g['trust']}/95</b> · Мощность: <b>{g['capacity']}</b>/мес"
            + (f" · Долг: <b>{rub(g['debt'])}</b>" if g["debt"] else ""))


def scene(g):
    b = sector(g)
    s = g["stage"]
    if s == 0:
        narrative = b["story"] if g["experience"] == "new" else b["owner"]
        return ("Неделя 0 · Идея", "На чём будете зарабатывать?",
                f"{narrative}\n\nНа руках {rub(g['capital'])}. "
                "Часть уйдёт на подготовку продукта, остальное должно покрыть работу бизнеса. "
                "Вы можете строить массовое предложение, продавать средний чек или идти в премиум.")
    if s == 1:
        p = product(g)
        return ("Неделя 2 · Первые расчёты", "Какую цену поставите?",
                f"В продаже — «{p[0]}». На подготовку ушло {rub(p[4])}. "
                f"Прямые затраты на заказ — {rub(g['cogs'])}. Постоянные расходы — {rub(g['fixed'])}/мес. "
                f"Мощность — до {g['capacity']} {b['unit']} в месяц.\n\n"
                "Часть клиентов приходит без платной рекламы: прохожие, поиск и первые рекомендации. Это исходное допущение симулятора. "
                "Дешевле — обычно больше спроса; дороже — выше маржа, но покупателей меньше. "
                "После выбора пройдёт первый месяц и придут первые деньги.")
    last = g["monthly"][-1]
    if s == 2:
        if last["lost"] > last["demand"] * .1:
            feedback = f"В отзывах пишут: «{b['mixed']}» Часть покупателей не дождалась покупки."
        elif last["profit"] < 0:
            feedback = f"В отзывах пишут: «{b['good']}» Но хороших отзывов пока недостаточно, чтобы покрыть расходы."
        else:
            feedback = f"В отзывах пишут: «{b['good']}» Появились первые рекомендации знакомым."
        return ("Месяц 1 · Первые деньги", "Что делать с обратной связью?",
                f"За первый месяц оплачено {last['orders']} {b['unit']}, выручка — {rub(last['revenue'])}. "
                f"Результат после затрат — {rub(last['profit'])}.\n\n{feedback}\n\n"
                "У вас есть три понятных пути: качество, повторные продажи или новый поток покупателей.")
    if s == 3:
        prev = g["monthly"][-2]
        dynamics = (f"Заказов стало на {last['orders']-prev['orders']} больше. " if last['orders'] >= prev['orders']
                    else f"Заказов стало на {prev['orders']-last['orders']} меньше. ")
        dynamics += ("Прибыль выросла." if last["profit"] > prev["profit"]
                     else "Но прибыль не выросла: рост заказов не всегда означает рост заработка.")
        return ("Месяц 2 · Клиенты", "Куда направите маркетинговый бюджет?",
                f"Ваше решение отразилось на цифрах. {dynamics} На счёте {rub(g['cash'])}. "
                f"Сейчас {b['channel']} приводят интерес, но {b['product_note']}.\n\n"
                "Можно купить быстрый спрос, договориться с партнёрами или вернуть тех, кто уже покупал. "
                "Реклама — расход, а не гарантия прибыли.")
    if s == 4:
        prev = g["monthly"][-2]
        spending = last["marketing"]
        if last["lost"]:
            hook = f"После вложений в привлечение спрос вырос, но вы не выполнили {last['lost']} заказов. Люди пишут, что {b['team']} не справляются."
        elif last["profit"] < prev["profit"] and spending:
            hook = f"Внимания к бизнесу стало больше, но реклама за {rub(spending)} не улучшила прибыль этого месяца."
        else:
            hook = f"{b['team'].capitalize()} работают без перегруза. Продажи идут, и теперь можно улучшить всю систему."
        return ("Месяц 3 · Управление", "Что делать с ресурсами компании?",
                f"{hook}\n\nНа счёте {rub(g['cash'])}. Постоянные расходы — {rub(g['fixed'])} каждый месяц, "
                f"мощность — {g['capacity']} {b['unit']}. Можно нанять людей, вложиться в процессы или оставить бизнес компактным.")
    if s == 5:
        change = "выросла" if g["monthly"][-1]["revenue"] > g["monthly"][-2]["revenue"] else "не выросла"
        return ("Месяц 4 · Точка выбора", "Какой будет ваша стратегия?",
                f"Прошло четыре месяца. Последняя выручка {change}, прибыль последнего месяца — "
                f"{rub(last['profit'])}. На счёте {rub(g['cash'])}.\n\n"
                "Появился шанс ускориться. Но рост может потребовать денег раньше, чем принесёт прибыль. "
                "В последний месяц вы можете инвестировать свои деньги, улучшить экономику, привлечь кредит или укрепить запас.")
    if s == 6:
        title, context, _ = event_v8(g)
        return ("Сюрприз · финальный раунд", title, context)
    raise ValueError("Finished")


def diagnose(g):
    m = g["monthly"]
    lost = sum(x["lost"] for x in m)
    revenue = sum(x["revenue"] for x in m)
    profit = sum(x["profit"] for x in m)
    marketing = sum(x["marketing"] for x in m)
    choices = [x["topic"] for x in g["history"]]
    if g["cash"] < 0:
        return "Кассовый разрыв", "Денег на счёте недостаточно для покрытия всех платежей. Прибыль и ликвидность нужно оценивать отдельно.", ["finance", "money"]
    if g["debt"] > 0:
        return "Рост с обязательствами", "На счёте есть деньги, но у бизнеса есть будущие выплаты по кредиту. Смотрите на деньги за вычетом долга.", ["money", "finance"]
    if lost > sum(x["orders"] for x in m) * .13:
        return "Спрос упирается в мощности", "Люди готовы покупать, но бизнес не успевает выполнять часть заказов. Рост рекламы без операционной системы ограничен.", ["team", "service"]
    if profit < 0:
        return "Продажи есть, прибыли пока нет", "Выручка не покрыла расходы за весь период. Вернитесь к марже одного заказа и постоянным затратам.", ["finance", "start"]
    if g["trust"] >= 73:
        return "Бизнес, к которому возвращаются", "Вы укрепили доверие. Хороший сервис может улучшать повторные продажи, но экономику всё равно нужно считать.", ["service", "marketing"]
    if m[-1]["revenue"] > m[0]["revenue"] * 1.22 and profit > 0:
        return "Растущий бизнес", "Оборот вырос, а прибыль за весь период положительная. Следующий шаг — убедиться, что рост устойчив.", ["marketing", "finance"]
    if marketing > revenue * .22:
        return "Сильный маркетинг, дорогой рост", "Привлечение потребовало заметного бюджета. Полезно сравнивать дополнительную маржу с расходами на рекламу.", ["marketing", "finance"]
    return "Управляемый бизнес", "Вы прошли несколько циклов решений и сохранили работающую модель. Следующий уровень — планировать спрос и деньги на несколько месяцев вперёд.", ["finance", "marketing"]


def ending(g):
    b = sector(g)
    months = g["monthly"]
    total_r = sum(x["revenue"] for x in months)
    total_p = sum(x["profit"] for x in months) - g.get("crisis_expense",0)
    total_orders = sum(x["orders"] for x in months)
    total_lost = sum(x["lost"] for x in months)
    archetype, narrative, topics = diagnose(g)
    net = g["cash"] - g["debt"]
    return {
        "title": archetype, "description": narrative, "topics": topics,
        "revenue": total_r, "profit": total_p, "orders": total_orders, "lost": total_lost,
        "cash": g["cash"], "net_cash": net, "investment": g["investments"],
        "positive_months": sum(x["profit"] > 0 for x in months), "unit_margin": g["price"]-g["cogs"],
        "business": b["name"],
    }



def final_text(g):
    r = ending(g)
    style, strong, improve, tags = profile_v8(g)
    lines = [
        " <b>Ваша бизнес-история: финал</b>",
        f"{sector(g)['icon']} <b>{esc(sector(g)['name'])}</b> · 7 решений · 5 месяцев",
        "", " <b>Ваш стиль управления</b>",
        f"<b>{esc(style)}</b>",
        f" <b>Сильная сторона:</b> {esc(strong)}",
        f" <b>Что подтянуть:</b> {esc(improve)}",
        "", visual_v8(g),
        f" Деньги на счёте: <b>{rub(g['cash'])}</b>",
        f" Выручка за пять месяцев: {rub(r['revenue'])}",
        f" Итоговая прибыль (с учётом кризиса): {rub(r['profit'])}",
        f" Непогашенный долг: {rub(g['debt'])}",
        f" Упущенные заказы: {r['lost']}",
        f" Потери на неожиданном событии: {rub(g.get('crisis_expense',0))}",
        "", " <b>История решений и последствия</b>",
    ]
    for h in g["history"]:
        lines.extend([f"<b>{h['stage']}. {esc(h['choice'])}</b>", "↳ "+esc(h["consequence"]), " "+esc(h.get("learning",""))])
    lines.extend(["", " <b>Ваша персональная подборка</b>",
                  "Материалы подобраны с учётом ваших решений, ошибок и стиля управления."])
    for key in picks_v8(g):
        name, url = COURSE_V8[key]
        lines.append(f"• <a href=\"{esc(tracked_url(url,g))}\">{esc(name)}</a> — {esc(g.get('_recommend_reasons',{}).get(key,'Для развития навыков управления'))}")
    lines.extend([
        f"• <a href=\"{esc(tracked_url(PLUS,g))}\">Подписка Курс+: 100+ курсов и подкастов</a>",
        "", " <b>Ваш бонус</b>",
        f"Промокод <code>{PROMO}</code> даёт скидку 20% на весь платный контент Альфа-Курса. "
        "Он уже добавлен в ссылки на курсы и подписку Курс+.",
        "", "<i>Это учебная игра. Финансовые показатели — модель, а не прогноз.</i>",
    ])
    return "\n".join(lines)


def intro_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Планирую открыть бизнес", callback_data="mode:new")],
        [InlineKeyboardButton("Уже управляю бизнесом", callback_data="mode:owner")],
    ])


def industry_keyboard():
    items=list(BUSINESSES.items())
    rows=[]
    for i in range(0,len(items),2):
        rows.append([InlineKeyboardButton(b["name"],callback_data=f"biz:{key}")
                     for key,b in items[i:i+2]])
    return InlineKeyboardMarkup(rows)


def portable_action_v10(g, selection):
    """Self-contained replay token, small enough for Telegram's 64-byte callback limit.

    Free Render instances may lose their local game JSON across deploys or sleep.
    The callback stores business, game nonce and preceding answer indices so the
    same deterministic game can be replayed if the file is gone.
    """
    history = "".join(str(h["choice_index"]) for h in g["history"])
    if len(history) != g["stage"]:
        raise ValueError("Missing choice history in a v10 game")
    token = f"v10:{g['business']}:{g['seed']}:{history or '-'}:{selection}"
    if len(token.encode("utf-8")) > 64:
        raise ValueError("Telegram callback token too long")
    return token


def decode_action_v10(token):
    """Return validated (business, nonce, preceding choices, selected choice)."""
    parts = token.split(":")
    if len(parts) != 5 or parts[0] != "v10":
        raise ValueError("Bad action token")
    _, business, seed_string, history_string, selected_string = parts
    if business not in BUSINESSES or not seed_string.isascii() or not seed_string.isdecimal():
        raise ValueError("Bad game id")
    if history_string == "-":
        history_string = ""
    if len(history_string) >= ROUNDS or any(c not in "01234" for c in history_string):
        raise ValueError("Invalid action history")
    if len(selected_string) != 1 or selected_string not in "01234":
        raise ValueError("Invalid option")
    seed = int(seed_string)
    if not (0 < seed < 1000000000):
        raise ValueError("Invalid game nonce")
    return business, seed, history_string, int(selected_string)


def replay_action_v10(uid, business, seed, history):
    """Restore a game exactly to the point represented by its next button."""
    game = create_game(uid, "new", business)
    game["seed"] = seed
    for digit in history:
        choice = int(digit)
        if not 0 <= choice < len(stage_choices(game)):
            raise ValueError("Invalid archived decision")
        apply_action(game, choice)
    if game["finished"] or game["stage"] != len(history):
        raise ValueError("Invalid archived game stage")
    return game


def game_history_v10(g):
    return "".join(str(h.get("choice_index", "?")) for h in g.get("history", []))


def choice_keyboard(g):
    """Only actions in the message; their callback can restore lost game state."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(label, callback_data=portable_action_v10(g, i))]
        for i, (label, _) in enumerate(stage_choices(g))
    ])


def final_keyboard(g):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Каталог курсов",url=tracked_url(CATALOG,g))],
        [InlineKeyboardButton("Курсы по подписке Курс+",url=tracked_url(PLUS_CATALOG,g))],
        [InlineKeyboardButton("Условия скидки 20%",callback_data="promo")],
        [InlineKeyboardButton("Начать новую игру",callback_data="reset")],
    ])


def scene_text(g):
    label, title, body = scene(g)
    options = stage_choices(g)
    actions = "\n".join(f"<b>{i+1}.</b> {esc(name)} — {esc(info)}" for i,(name,info) in enumerate(options))
    if g["stage"] == 6:
        return (f" <b>БОНУСНЫЙ РАУНД · 7/7</b>\n\n"
                f"<b>{esc(title)}</b>\n\n{esc(body)}\n\n{actions}\n\n"
                f" Резерв: {rub(g['cash'])} ·  Доверие: {g['trust']}/95")
    return (f"{sector(g)['icon']} <b>{esc(label)}</b> · шаг {g['stage']+1}/{ROUNDS}\n\n"
            f"<b>{esc(title)}</b>\n\n{esc(body)}\n\n{actions}\n\n"
            + visual_v8(g) + f"\n Резерв: {rub(g['cash'])} ·  Доверие: {g['trust']}/95\n"
            + " Цифры подробнее: /stats")



# ---------- MVP v9: six clear decisions, one unannounced mid-game crisis ----------
_previous_apply_action = apply_action

# Concrete customer-facing scenarios. Keep choices mapped to existing economics.
SCENARIO_DETAIL = {
 "coffee": {
  "problem": "Утром у стойки образуется очередь: несколько гостей уходят, не дождавшись заказа.",
  "service": "Добавить бариста на утреннюю смену", "loyalty": "Выдать постоянным гостям карту на шестой кофе",
  "discount": "Раздать новым гостям купоны на первый заказ", "ignore": "Не отвечать на жалобы об очереди",
  "team": "В утренние часы заказы собираются медленнее, чем в остальное время.",
  "hire": "Нанять бариста для утренних смен", "automate": "Настроить предзаказ и выдачу без очереди",
  "lean": "Сократить часы работы в спокойное время", "fire": "Убрать одного бариста из расписания",
  "growth": "Потратить 85 000 ₽ на рекламу завтраков", "margin": "Потратить 23 000 ₽ на нового поставщика продуктов",
  "loan": "Взять 160 000 ₽ на рекламу и расширение", "steady": "Потратить 10 000 ₽ на сообщения постоянным гостям",
  "risky": "Взять 155 000 ₽ и сразу потратить 115 000 ₽ на рекламу",
 },
 "shop": {
  "problem": "Покупатели жалуются: популярных размеров нет в наличии, а магазин не предлагает их заказать.",
  "service": "Организовать предзаказ недостающих размеров", "loyalty": "Ввести бонусы за повторную покупку",
  "discount": "Раздать новичкам купоны на первую покупку", "ignore": "Оставить жалобы о размерах без ответа",
  "team": "В выходные примерочные заняты, а сборка онлайн-заказов задерживается.",
  "hire": "Нанять сотрудника на примерочные и заказы", "automate": "Внедрить учёт размеров и онлайн-остатков",
  "lean": "Сократить часы работы магазина в будни", "fire": "Уволить одного продавца",
  "growth": "Потратить 85 000 ₽ на рекламу коллекции", "margin": "Потратить 23 000 ₽ на поиск выгодных поставок",
  "loan": "Взять 160 000 ₽ для продвижения магазина", "steady": "Потратить 10 000 ₽ на рассылку покупателям",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
 "beauty": {
  "problem": "Клиенты жалуются на ожидание: время записи сдвигается, и мастера не всегда предупреждают.",
  "service": "Ввести контроль времени записи", "loyalty": "Дать бонус за повторный визит",
  "discount": "Предложить скидку на первый визит", "ignore": "Не отвечать на жалобы об ожидании",
  "team": "На вечерние часы не хватает свободных окон для записи.",
  "hire": "Нанять ещё одного мастера", "automate": "Внедрить онлайн-запись и напоминания",
  "lean": "Сократить аренду часов в будни", "fire": "Сократить одного мастера",
  "growth": "Потратить 85 000 ₽ на рекламу услуг студии", "margin": "Потратить 23 000 ₽ на пересмотр закупок расходников",
  "loan": "Взять 160 000 ₽ для продвижения студии", "steady": "Потратить 10 000 ₽ на возвращение клиентов",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
 "ecom": {
  "problem": "В отзывах пишут, что доставка задерживается и покупатели не знают статус заказа.",
  "service": "Ускорить сборку заказов и сообщать сроки", "loyalty": "Начислять бонусы за повторный заказ",
  "discount": "Дать купон на первую покупку", "ignore": "Игнорировать жалобы на доставку",
  "team": "Склад не всегда успевает упаковать заказы к отправке.",
  "hire": "Нанять сотрудника на упаковку заказов", "automate": "Внедрить автоматическую сборку накладных",
  "lean": "Уменьшить часы работы склада", "fire": "Сократить упаковщика",
  "growth": "Потратить 85 000 ₽ на рекламу магазина", "margin": "Потратить 23 000 ₽ на пересмотр условий закупок",
  "loan": "Взять 160 000 ₽ для привлечения покупателей", "steady": "Потратить 10 000 ₽ на повторные продажи",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
 "school": {
  "problem": "Ученики жалуются, что проверка домашних заданий задерживается на несколько дней.",
  "service": "Ускорить проверку домашних заданий", "loyalty": "Предложить выпускникам следующий курс с бонусом",
  "discount": "Дать новичкам скидку на первую программу", "ignore": "Не отвечать на жалобы учеников",
  "team": "Эксперты проводят занятия, но не успевают проверять домашние задания.",
  "hire": "Нанять куратора для проверки работ", "automate": "Внедрить автоматическую проверку тестов",
  "lean": "Сократить число часов живых разборов", "fire": "Сократить одного куратора",
  "growth": "Потратить 85 000 ₽ на рекламу программы", "margin": "Потратить 23 000 ₽ на оптимизацию платформы",
  "loan": "Взять 160 000 ₽ для набора учеников", "steady": "Потратить 10 000 ₽ на работу с выпускниками",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
 "agency": {
  "problem": "Клиент недоволен: на согласование проекта ушло больше времени, чем было обещано.",
  "service": "Назначить менеджера для контроля сроков", "loyalty": "Предложить текущим клиентам регулярное сопровождение",
  "discount": "Снизить цену первого проекта для новых клиентов", "ignore": "Не отвечать клиенту о задержке",
  "team": "Специалисты одновременно ведут несколько проектов, сроки сдачи начинают сдвигаться.",
  "hire": "Нанять менеджера проектов", "automate": "Внедрить шаблоны и автоматизацию согласований",
  "lean": "Сократить расходы на подрядчиков", "fire": "Сократить одного специалиста",
  "growth": "Потратить 85 000 ₽ на привлечение B2B-клиентов", "margin": "Потратить 23 000 ₽ на стандартизацию работ",
  "loan": "Взять 160 000 ₽ на привлечение новых клиентов", "steady": "Потратить 10 000 ₽ на общение с текущими клиентами",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
 "food": {
  "problem": "На вечерних заказах курьеры опаздывают, а клиенты жалуются на остывшую еду.",
  "service": "Пересмотреть маршруты доставки", "loyalty": "Начислять бонусы за повторные заказы",
  "discount": "Дать скидку на первый заказ", "ignore": "Не отвечать на жалобы о доставке",
  "team": "В часы ужина кухня и курьеры едва успевают обслуживать заказы.",
  "hire": "Нанять дополнительного курьера", "automate": "Настроить автоматическое распределение заказов",
  "lean": "Сократить часы работы кухни днём", "fire": "Сократить курьеров в вечерние смены",
  "growth": "Потратить 85 000 ₽ на рекламу ужинов", "margin": "Потратить 23 000 ₽ на поиск нового поставщика",
  "loan": "Взять 160 000 ₽ для продвижения доставки", "steady": "Потратить 10 000 ₽ на сообщения постоянным клиентам",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
 "app": {
  "problem": "Пользователи пишут, что не могут найти нужную функцию в личном кабинете.",
  "service": "Переработать подсказки в интерфейсе", "loyalty": "Дать действующим клиентам бонус за продление",
  "discount": "Предложить скидку на первую подписку", "ignore": "Не отвечать на обращения в поддержку",
  "team": "Разработчики заняты исправлением ошибок, а обращения в поддержку копятся.",
  "hire": "Нанять специалиста поддержки", "automate": "Внедрить базу знаний и автоответы",
  "lean": "Сократить расходы на внешние сервисы", "fire": "Сократить одного специалиста поддержки",
  "growth": "Потратить 85 000 ₽ на рекламу подписки", "margin": "Потратить 23 000 ₽ на оптимизацию инфраструктуры",
  "loan": "Взять 160 000 ₽ на продвижение подписки", "steady": "Потратить 10 000 ₽ на письма действующим клиентам",
  "risky": "Взять 155 000 ₽ и потратить 115 000 ₽ на рекламу",
 },
}

_original_event_v8 = event_v8

def event_v8(g):
    """Replace physical supply disruption with relevant service interruption."""
    name, text, choices = _original_event_v8(g)
    if g["seed"] % len(SURPRISES) != 0:
        return name, text, choices
    business=g["business"]
    if business not in ("school","agency","app"):
        return name,text,choices
    situations={
        "school":("Преподаватель не пришёл на занятие",
                  "Сегодня вечером оплаченный урок, но преподаватель сообщил, что не сможет его провести. Ученики уже ждут ссылку."),
        "agency":("Подрядчик сорвал срок проекта",
                  "До сдачи проекта клиенту остался один день. Подрядчик признался, что работа ещё не готова."),
        "app":("Перед запуском произошёл сбой",
               "Сегодня пользователи ждут обновление, но критическая ошибка не позволяет открыть сервис."),
    }
    title,story=situations[business]
    labels=[
        ("Сразу предупредить и предложить замену","Вы сообщили о проблеме и нашли замену. Организация обошлась в 18 000 ₽, доверие удалось сохранить."),
        ("Срочно исправить любой ценой","Экстренное решение стоило 72 000 ₽. Проблема устранена, но деньги на счёте заметно сократились."),
        ("Промолчать до последнего","Клиенты узнали о срыве сами. Возвраты и компенсации составили 95 000 ₽, доверие снизилось."),
    ]
    revised=[(labels[i][0],item[1],item[2],item[3],item[4],labels[i][1]) for i,item in enumerate(choices)]
    return title,story,revised


def stage_choices(g):
    """Every choice is a specific action matching the question and industry."""
    step=g["stage"]
    detail=SCENARIO_DETAIL[g["business"]]
    if step==0:
        return [(p[0],"") for p in sector(g)["products"]]
    if step==1:
        base=g["price"]
        price=lambda m:max(10,int(round(base*m/10))*10)
        return [(f"Продавать за {rub(price(m))}","") for m in (.90,1.00,1.17)] + [
            (f"Продавать за {rub(max(10,int(g['cogs']*.83)))}","")
        ]
    if step==2:
        return [(detail[key],"") for key in ("service","loyalty","discount","ignore")]
    if step==3:
        return [(x[0],"") for x in event_v8(g)[2]]
    if step==4:
        return [(detail[key],"") for key in ("hire","automate","lean","fire")]
    if step==5:
        return [(detail[key],"") for key in ("growth","margin","loan","steady","risky")]
    return []

def apply_action(g, index):
    step = g["stage"]
    if step != 3:
        choice_label = stage_choices(g)[index][0]
        _previous_apply_action(g, index)
        if g["history"]:
            g["history"][-1]["choice"] = choice_label
        if step == 1:
            g["history"][-1]["consequence"] = (f"Вы назначили цену {rub(g['price'])}. " + g["history"][-1]["consequence"])
        if g["stage"] >= ROUNDS:
            g["finished"] = True
        if step == 0:
            h = g["history"][-1]
            product_info = product(g)
            setup = product_info[4] + (RISK_CHOICES[0][2] if index >= len(sector(g)["products"]) else 0)
            g["launch_spent"] = setup
            h["consequence"] = (
                f"Вы выбрали «{h['choice']}». На запуск и подготовку продукта направлено {rub(setup)}. "
                f"Это разовые вложения: они уже вычтены из денежного остатка, но не из ежемесячной прибыли. "
                f"Себестоимость одного заказа — {rub(g['cogs'])}; она будет учитываться только при продаже. "
                + ("Запуск нескольких продуктов сразу увеличил расходы и риск." if index >= len(sector(g)["products"]) else
                   "Следующий шаг — установить цену и увидеть результат первых продаж.")
            )
            h["learning"] = "Вложения в запуск, себестоимость заказа и ежемесячные расходы — три разные статьи."
        return
    event_name, event_intro, variants = event_v8(g)
    label, delta, trust_delta, topic, flag, outcome = variants[index]
    g["_choice_index"] = index
    g["_risky_turn"] = flag in ("impulsive","avoid")
    g["cash"] += delta
    g["crisis_impact"] = delta
    g["crisis_expense"] = max(0,-delta)
    g["trust"] = max(15,min(95,g["trust"]+trust_delta))
    if flag in ("impulsive","avoid"):
        g.setdefault("risk_flags",[]).append(flag)
    add_history(g,label,outcome,topic,-delta)
    g["history"][-1]["dimension"] = "resilience"
    g["history"][-1]["trait"] = flag
    g["history"][-1]["learning"] = (
        "Под давлением особенно важно оценивать последствия для денег и отношений с клиентами."
    )
    g["stage"] += 1
    settle_month(g)  # Third month, after the crisis. Direct crisis payment is booked separately.

def visual_v8(g):
    m=g.get("monthly",[])
    if not m:
        return f" На счёте: {rub(g['cash'])} ·  Доверие: {g['trust']}/95"
    last=m[-1]
    arrow = "" if last["profit"] >= 0 else ""
    return (f" <b>Результат за {len(m)}-й месяц</b>\n"
            f"{arrow} Прибыль: {rub(last['profit'])}\n"
            f" Продажи: {counted_units(g,last['orders'])} ·  На счёте: {rub(g['cash'])}\n"
            f" Доверие: {g['trust']}/95")

def scene(g):
    step=g["stage"]
    b=sector(g)
    detail=SCENARIO_DETAIL[g["business"]]
    if step==0:
        intro=b["story"] if g["experience"]=="new" else b["owner"]
        items="; ".join(x[0] for x in b["products"])
        return ("Запуск","С какого предложения начнёте продажи?",
                f"{intro}\n\nВ бюджете на запуск {rub(g['capital'])}. "
                f"На выбор есть три предложения: {items}. Какое запустите первым?")
    if step==1:
        p=product(g)
        return ("Первые продажи",SALE_QUESTION[g["business"]],
                f"Вы подготовили «{p[0]}». Подготовка обошлась в {rub(g.get('launch_spent',g['investments']))} — "
                "эта сумма уже списана со счёта. "
                f"Себестоимость {COST_UNIT[g['business']]} — {rub(g['cogs'])}. "
                "Теперь нужно назначить цену, по которой клиенты будут покупать продукт.")
    if step==2:
        m=g["monthly"][-1]
        return ("Обратная связь","Что предпримете после такого отзыва?",
                f"За первый месяц было {counted_units(g,m['orders'])}. "
                f"В отзыве написали: «{b['mixed']}»\n\n"
                f"{detail['problem']}")
    if step==3:
        name,story,_=event_v8(g)
        return ("Непредвиденный случай",name+" — какое решение примете?",story)
    if step==4:
        m=g["monthly"][-1]
        lost=(f"В прошлом месяце не удалось выполнить {counted_units(g,m['lost'])}. "
              if m["lost"] else "")
        return ("Работа команды","Что сделаете с нагрузкой и расходами?",
                f"{lost}{detail['team']} "
                f"Сейчас на счёте {rub(g['cash'])}, постоянные расходы — {rub(g['fixed'])} в месяц.")
    if step==5:
        last=g["monthly"][-1]
        return ("План на месяц","Как распорядитесь бюджетом в следующем месяце?",
                f"После четырёх месяцев работы на счёте {rub(g['cash'])}. "
                f"За последний месяц прибыль составила {rub(last['profit'])}. "
                "Выберите одно действие. Его последствия повлияют на результаты следующего месяца.")
    raise ValueError("Игра завершена")


def scene_text(g):
    """A short story and one question; choices are only in Telegram buttons."""
    label, title, body = scene(g)
    message = (
        f"<b>Эпизод {g['stage'] + 1}/{ROUNDS} · {esc(label)}</b>\n\n"
        f"{esc(body.strip())}\n\n"
        f"<b>{esc(title)}</b>"
    )
    if g["stage"] == 0:
        message += f"\n\n💰 Резерв: {rub(g['cash'])}"
    return message


def final_status_v9(g):
    total=sum(x["profit"] for x in g["monthly"])-g.get("crisis_expense",0)
    available=g["cash"]-g["debt"]
    if g["cash"]<=0 or available < -g["capital"]*.15:
        return ("Бизнес закрылся",
                "По итогам игры денег на дальнейшую работу не осталось. "
                "Посмотрите, какие решения повлияли на расходы и продажи.",
                ["Сравните расходы с доходом от продаж.",
                 "Перед новым вложением оцените запас денег.",
                 "Проверьте, сколько заказов бизнес способен выполнить."])
    if total<0 or available<g["capital"]*.35 or g["trust"]<35:
        return ("Бизнесу нужен запас прочности",
                "Бизнес продолжает работать. При текущих расходах и продажах "
                "стоит укрепить финансовый запас.",
                ["Посмотрите, после какого решения прибыль снизилась.",
                 "Сравните дополнительные расходы с прибылью от новых заказов.",
                 "Проверьте, какие действия помогают клиентам возвращаться."])
    return ("Бизнес растёт",
            "По итогам игры бизнес получил положительный результат. "
            "Посмотрите, какие решения помогли его сохранить.",
            ["Сравните изменения прибыли и денег на счёте.",
             "Проверьте, какой способ роста принёс больше заказов.",
             "Следите, успевает ли команда обслуживать новых клиентов."])


def final_messages_v8(g):
    name,lead,actions=final_status_v9(g)
    style,strong,improve,_=profile_v8(g)
    total=sum(x["profit"] for x in g["monthly"])-g.get("crisis_expense",0)
    overview = (" <b>Ваша бизнес-история: финал</b>\n\n"
                f"<b>{name}</b>\n{esc(lead)}\n\n"
                f" На счёте: {rub(g['cash'])}\n"
                f" Обязательства: {rub(g['debt'])}\n"
                f" Прибыль за 5 месяцев (включая кризис): {rub(total)}\n"
                f" Доверие: {g['trust']}/95\n\n"
                "<b>Следующие шаги</b>\n"
                + "\n".join(f"{i+1}. {esc(v)}" for i,v in enumerate(actions)))
    profile = (f" <b>Ваш стиль: {esc(style)}</b>\n"
               f" {esc(strong)}\n {esc(improve)}")
    for h in g["history"]:
        profile += (f"\n\n<b>Решение {h['stage']}: {esc(h['choice'])}</b>\n"
                    f"{esc(h['consequence'])}\n {esc(h.get('learning',''))}")
    # The game result is sent in separate messages to prevent Telegram's length limit.
    sections=[overview]
    if len(profile)<=3800:
        sections.append(profile)
    else:
        intro=profile.split("\n\n<b>Решение 1:")[0]
        sections.append(intro)
        for h in g["history"]:
            sections.append(f"<b>Решение {h['stage']}: {esc(h['choice'])}</b>\n"
                            f"{esc(h['consequence'])}\n {esc(h.get('learning',''))}")
    material=[" <b>Что изучить дальше</b>"]
    for key in picks_v8(g):
        n,url=COURSE_V8[key]
        material.append(f"• <a href=\"{esc(tracked_url(url,g))}\">{esc(n)}</a>")
    material.extend([f"• <a href=\"{esc(tracked_url(PLUS,g))}\">Курс+ — 100+ курсов и подкастов</a>",
                     f" <b>Скидка 20% на весь платный контент Альфа-Курса</b> по промокоду <code>{PROMO}</code>. " 
                     "Промокод уже подставлен в ссылки на курсы и подписку Курс+ — переходите и выбирайте обучение."])
    sections.append("\n".join(material))
    return sections

def final_text(g):
    return "\n\n".join(final_messages_v8(g))


# All eight businesses now have short, sector-specific stories and itemized economics.
_generic_create_game=create_game
_generic_stage_choices=stage_choices
_generic_scene=scene
_generic_apply_action=apply_action
_generic_report_text=report_text if "report_text" in globals() else None
_generic_final_messages=final_messages_v8

def create_game(uid,experience,industry):
    g=_generic_create_game(uid,experience,industry)
    if industry=="coffee":
        coffee_model.init(g)
    else:
        industry_model.init(g,BUSINESSES[industry])
    return g

def stage_choices(g):
    if g["business"]=="coffee":
        return [(label,"") for label in coffee_model.options(g)]
    return [(label,"") for label in industry_model.options(g)]

def scene(g):
    if g["business"]=="coffee":
        return coffee_model.scene(g)
    return industry_model.scene(g)

def apply_action(g,index):
    """Apply one decision and retain numerical evidence for personalized feedback."""
    prev=g["monthly"][-1].copy() if g.get("monthly") else None
    trust_before=g["trust"]
    capex_before=g["investments"]
    crisis_before=g["crisis_expense"]
    if g["business"]=="coffee":
        coffee_model.apply(g,index)
        coffee_model.reconcile(g)
    else:
        industry_model.apply(g,index)
        industry_model.reconcile(g)
    h=g["history"][-1]
    h["choice_index"]=index
    h["trust_delta"]=g["trust"]-trust_before
    h["investment_delta"]=g["investments"]-capex_before
    h["crisis_loss_delta"]=g["crisis_expense"]-crisis_before
    if prev is not None and g["monthly"]:
        now=g["monthly"][-1]
        h["orders_delta"]=now["orders"]-prev["orders"]
        h["profit_delta"]=now["profit"]-prev["profit"]
        h["current_month_profit"]=now["profit"]
    elif g["monthly"]:
        h["current_month_profit"]=g["monthly"][-1]["profit"]

def decision_signal_v11(g):
    """Recognize verifiable changes, without praising an answer as correct."""
    h=g["history"][-1]
    if g["stage"]==1:
        return "Предложение выбрано. Расходы на запуск уже учтены."
    if g["stage"]==2:
        if g["monthly"][-1]["profit"]>0:
            return "Выручка первого месяца покрыла расходы. Можно сравнить способы роста."
        return "Первый месяц показал, сколько стоит каждая продажа. Сравните способы увеличить прибыль."
    change=h.get("profit_delta",0)
    trust=h.get("trust_delta",0)
    current=h.get("current_month_profit",0)
    if h.get("risky") and trust<0:
        return "Доверие клиентов снизилось. Посмотрите, как это повлияет на повторные заказы."
    if change>0:
        return ("Прибыль выросла. Проверьте, какие расходы и продажи изменились."
                if current>=0 else
                "Убыток стал меньше. Бизнес ещё не вышел в плюс, но изменение можно оценить по цифрам.")
    if trust>0 and change<=0:
        return "Доверие клиентов выросло. Следующий шаг — сравнить дополнительные расходы с продажами."
    if current>0:
        return "Бизнес сохранил прибыль. Теперь можно сравнить разные варианты развития."
    return "Прибыль снизилась. Посмотрите, какие расходы изменились и сколько заказов выполнил бизнес."


def personal_review_v11(g):
    """Explain one effective decision and one trade-off using actual game numbers."""
    history=g["history"]
    measured=[h for h in history if h.get("profit_delta") is not None]
    positive=[h for h in measured if h["profit_delta"]>0 and not h.get("risky")]
    meaningful=[h for h in positive if h["stage"] in (3,5,6)]
    top=max(meaningful or positive,key=lambda h:h["profit_delta"]) if positive else None
    quote=lambda h: h["choice"] if h["choice"].startswith("«") else f"«{h['choice']}»"
    if top:
        delta=top.get("orders_delta",0)
        if delta>0:
            sales=f"продажи выросли на {counted_units(g,delta)}"
        elif delta<0:
            sales=f"продажи снизились на {counted_units(g,abs(delta))}"
        else:
            sales="количество продаж не изменилось"
        strength=(f"После решения {quote(top)} прибыль месяца выросла на "
                  f"{rub(top['profit_delta'])}, а {sales}. "
                  "Сравнение показывает, как это решение повлияло на результат.")
        strong_dimension=top.get("dimension","growth")
        positive_reason=f"После решения {quote(top)} прибыль выросла на {rub(top['profit_delta'])}."
    elif g["monthly"][0]["profit"]>0:
        strength=(f"С ценой {quote(history[1])} первый месяц принёс "
                  f"{rub(g['monthly'][0]['profit'])} прибыли после постоянных расходов.")
        strong_dimension="finance"
        positive_reason="Первый месяц показал положительную прибыль после постоянных расходов."
    else:
        strength=(f"Вы проверили предложение {quote(history[0])} на пяти учебных месяцах. "
                  "По расчётам игры теперь видно, какие расходы влияют на результат.")
        strong_dimension="strategy"
        positive_reason="Вы сравнили результаты решений за пять месяцев."

    risky=[h for h in measured if h.get("risky") and h.get("trust_delta",0)<0]
    declining=[h for h in measured if h["profit_delta"]<0]
    missed=max(risky,key=lambda h:abs(h.get("trust_delta",0))) if risky else (
        min(declining,key=lambda h:h["profit_delta"]) if declining else None)
    if missed:
        if missed.get("risky") and missed.get("trust_delta",0)<0:
            points=abs(missed["trust_delta"])
            weakness=(f"После ответа {quote(missed)} доверие снизилось на {points} пунктов. "
                      "В похожей ситуации сравните варианты ответа и оцените влияние на повторные покупки.")
            improvement_reason=f"После ответа {quote(missed)} доверие снизилось на {points} пунктов."
        else:
            loss=abs(missed["profit_delta"])
            weakness=(f"После решения {quote(missed)} прибыль месяца снизилась на {rub(loss)}. "
                      "Сравните новые расходы с доходом от дополнительных продаж.")
            improvement_reason=f"После решения {quote(missed)} прибыль снизилась на {rub(loss)}."
        weak_dimension=missed.get("dimension","finance")
    elif g["monthly"][-1]["profit"]<=0:
        weakness=(f"Прибыль последнего месяца — {rub(g['monthly'][-1]['profit'])}. "
                  "Перед дальнейшими вложениями проверьте цену, себестоимость и постоянные расходы.")
        improvement_reason="Последний месяц закончился с убытком. Полезно проверить финансовый план."
        weak_dimension="finance"
    else:
        weakness=(f"Для следующего шага можно проверить другой вариант решения "
                  f"{quote(history[-1])} с небольшими затратами и сравнить результаты.")
        improvement_reason="Сравните два способа развития по прибыли и затратам."
        weak_dimension="growth"

    mapping={"customers":"negotiation","resilience":"plan","growth":"growth",
             "marketing":"growth","finance":"plan","team":"agents","strategy":"plan"}
    first=mapping.get(weak_dimension,"plan")
    second=mapping.get(strong_dimension,"plan")
    if second==first:
        second="plan" if first!="plan" else "growth"
    return strength,weakness,[(first,improvement_reason),(second,positive_reason)]


def concise_feedback_v10(g):
    """One narrative result and up to two numbers. Full accounting stays in /stats."""
    h = g["history"][-1]
    note = str(h.get("consequence", "")).splitlines()[0].strip()
    limit = 150 if g["stage"] in (3, 5) else 245
    if len(note) > limit:
        cut = note.rfind(". ", 0, limit)
        if cut > 80:
            note = note[:cut + 1]
        else:
            note = note[:limit - 1].rsplit(" ", 1)[0] + "…"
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
    return f"{heading}\n\n{esc(note)}\n\n{result}\n\nПодробности — /stats" + learning_hint_v12(g)


def management_diagnosis_v11(g):
    """Explain *why* one learning recommendation fits this exact playthrough.

    No random weights, labels, industry stereotypes or unrelated catalogue picks.
    Select the strongest observed risk, using game ledger and saved decisions.
    If no meaningful loss occurred, recommend a growth opportunity rather than
    inventing an error.
    """
    history = g["history"]
    months = g["monthly"]
    strength, _, _ = personal_review_v11(g)
    candidates = []

    def add(priority, course, category, evidence, next_step):
        candidates.append((priority, len(candidates), {
            "course": course, "category": category, "evidence": evidence,
            "next_step": next_step, "strength": strength,
        }))

    # 5th decision: relationship with a real customer.
    client = history[4]
    trust_loss = -client.get("trust_delta", 0)
    if trust_loss > 0:
        add(100 + min(20, trust_loss), "negotiation", "Общение с клиентами",
            f"Вы ответили клиенту: «{client['choice'].strip('«»')}». "
            f"Доверие снизилось на {trust_loss} пунктов.",
            "В следующий раз предложите клиенту понятный вариант решения "
            "и согласуйте ожидания, прежде чем закрывать обращение.")

    # 6th decision: money spent on acquiring new customers. Changes between
    # months are observations, not proof of advertising attribution.
    campaign = history[5]
    campaign_profit = campaign.get("profit_delta")
    campaign_orders = campaign.get("orders_delta")
    if (campaign.get("choice_index") != 3 and campaign_profit is not None
            and campaign_profit < 0):
        add(75 + min(18, int(abs(campaign_profit) / 20000)), "growth",
            "Окупаемость продвижения",
            f"После решения «{campaign['choice'].strip('«»')}» прибыль месяца "
            f"стала на {rub(abs(campaign_profit))} меньше, чем в предыдущем месяце."
            + (f" Продажи изменились на {counted_units(g, campaign_orders)}."
               if campaign_orders is not None and campaign_orders > 0 else ""),
            "Перед повторением кампании сравните дополнительные заказы, "
            "маржу с заказа и стоимость продвижения. По одной динамике "
            "прибыли нельзя доказать эффект рекламы.")

    # First-month economics: product + price. This is a direct model result.
    first_month = months[0]
    if first_month["profit"] < 0:
        add(85 + min(10, int(abs(first_month["profit"]) / 50000)), "plan",
            "Финансовая модель",
            f"После выбора цены «{history[1]['choice'].strip('«»')}» первый месяц "
            f"закончился убытком {rub(abs(first_month['profit']))}.",
            "До следующего запуска посчитайте маржу с продажи, "
            "постоянные расходы и объём продаж для безубыточности.")

    # Operating capacity is a real constraint, even for a profitable business.
    lost = max((m.get("lost", 0) for m in months), default=0)
    if lost:
        overload_month = max(months, key=lambda m: m.get("lost", 0))
        lost_share = lost / max(1, overload_month.get("demand", 0))
        if lost_share >= .10:
            digital_work = g["business"] in ("app", "agency", "school", "ecom")
            add(68 + int(12 * min(1, lost_share)),
                "aifund" if digital_work else "plan",
                "Ограничение мощности",
                f"В {overload_month['month']}-м игровом месяце спрос превышал "
                f"возможности бизнеса: не удалось выполнить {counted_units(g, lost)}.",
                ("Проверьте, какие повторяющиеся задачи можно упростить "
                 "или автоматизировать, прежде чем усиливать продвижение."
                 if digital_work else
                 "Сравните стоимость увеличения мощности с маржой "
                 "от заказов, которые сейчас не удаётся выполнить."))

    # Financial safety: do not confuse capex and accounting profit.
    if g["cash"] < g["capital"] * .30:
        add(82, "plan", "Запас денег",
            f"К концу игры на счёте осталось {rub(g['cash'])} "
            f"при стартовом запасе {rub(g['capital'])}.",
            "Составьте денежный план: учтите вложения, ежемесячные "
            "расходы и резерв на непредвиденные ситуации.")

    # Process improvement is a relevant development path for a digital
    # business when the player deliberately kept existing manual operations.
    # It is an opportunity, not an incorrectly scored "bad" decision.
    if (g["business"] in ("app", "school", "agency")
            and history[2].get("choice_index") == 3):
        add(58, "aifund", "Автоматизация процессов",
            f"Когда потребовалось обслуживать больше клиентов, вы выбрали "
            f"«{history[2]['choice'].strip('«»')}». Вы сохранили резерв, "
            "но пока не изменили способы работы команды.",
            "Выберите одну повторяющуюся задачу — ответы на вопросы, "
            "подготовку материалов или обработку заявок — и проверьте, "
            "можно ли ускорить её с помощью ИИ без потери качества.")

    # If the user made financially sound choices, avoid a fake 'mistake'.
    if not candidates:
        add(1, "growth", "Следующий этап роста",
            f"Вы завершили игру с прибылью {rub(months[-1]['profit'])} "
            "в последнем месяце и не столкнулись с явной критической ошибкой.",
            "Проверьте ещё один канал привлечения небольшим тестом "
            "и сравните доход от новых заказов с расходами.")

    _, _, selected = max(candidates, key=lambda c: (c[0], -c[1]))
    return selected


COURSE_VALUE_V11 = {
    "plan": "Научиться рассчитывать расходы, доходы и финансовый запас до нового вложения.",
    "growth": "Разобраться, как выбирать каналы привлечения и оценивать результат продвижения.",
    "negotiation": "Подготовиться к сложным разговорам и согласовывать условия с клиентами.",
    "aifund": "Узнать, какие повторяющиеся задачи бизнеса можно ускорить с помощью нейросетей.",
}


def learning_paths_v12(g):
    """Three complementary learning paths linked to observed game decisions.

    A primary path comes from the existing evidence-based diagnosis.
    The other two cover different decisions, not random industry stereotypes.
    Buying several separate courses is not assumed necessary.
    """
    if not g.get("finished") or len(g["history"]) != ROUNDS:
        raise ValueError("Recommendations require a completed game")
    history = g["history"]
    primary = management_diagnosis_v11(g)
    candidates = []

    def add(key, priority, evidence):
        if key in COURSE_VALUE_V11 and key in COURSE_V8:
            candidates.append((priority, key, evidence))

    # Pricing / financial model (first paid month).
    first = g["monthly"][0]
    price_label = history[1]["choice"].strip("«»")
    if first["profit"] < 0:
        finance_reason = (
            f"При цене «{price_label}» первый месяц завершился убытком "
            f"{rub(abs(first['profit']))}. Курс поможет проверить точку безубыточности."
        )
        finance_priority = 82
    elif g["cash"] < g["capital"] * .3:
        finance_reason = (
            f"Вы начали с {rub(g['capital'])}, а завершили с {rub(g['cash'])} "
            "на счёте. Важно отделять прибыль от денег для следующего месяца."
        )
        finance_priority = 76
    else:
        finance_reason = (
            f"В первый месяц при выбранной цене «{price_label}» прибыль "
            f"составила {rub(first['profit'])}. Курс поможет планировать "
            "следующие вложения, не теряя запас денег."
        )
        finance_priority = 30
    add("plan", finance_priority, finance_reason)

    # Customer relationship (fifth decision) with measured direct trust delta.
    client = history[4]
    trust_delta = int(client.get("trust_delta", 0))
    client_choice = client["choice"].strip("«»")
    if trust_delta < 0:
        customer_reason = (
            f"Вы ответили клиенту: «{client_choice}». В модели доверие "
            f"снизилось на {abs(trust_delta)} пунктов. "
            "Здесь помогут навыки сложных переговоров."
        )
        customer_priority = 86
    elif trust_delta > 0:
        customer_reason = (
            f"Решение «{client_choice}» повысило доверие на "
            f"{trust_delta} пунктов. Курс поможет закрепить "
            "этот подход в сложных разговорах."
        )
        customer_priority = 34
    else:
        customer_reason = (
            f"В разговоре с клиентом вы выбрали «{client_choice}». "
            "Курс поможет точнее согласовывать ожидания."
        )
        customer_priority = 28
    add("negotiation", customer_priority, customer_reason)

    # Marketing (sixth decision): observed month-on-month result, never claim
    # the full change was caused only by this single marketing decision.
    campaign = history[5]
    marketing_choice = campaign["choice"].strip("«»")
    change = campaign.get("profit_delta")
    if campaign.get("choice_index") == 3:
        marketing_reason = (
            f"В продвижении вы выбрали «{marketing_choice}». "
            "Следующий шаг — проверить один канал небольшим тестом "
            "и оценить стоимость привлечения."
        )
        marketing_priority = 44
    elif change is not None and change < 0:
        marketing_reason = (
            f"В месяц после выбора «{marketing_choice}» прибыль была на "
            f"{rub(abs(change))} ниже предыдущей. Курс поможет "
            "отдельно проверить окупаемость продвижения."
        )
        marketing_priority = 74
    else:
        marketing_reason = (
            f"Вы выбрали «{marketing_choice}» для продвижения. "
            "Курс поможет сравнивать каналы по расходам, "
            "марже и дополнительным заказам."
        )
        marketing_priority = 42
    add("growth", marketing_priority, marketing_reason)

    # AI must be motivated by a real operational bottleneck, not merely a
    # digital sector label. This is an opportunity, not a guaranteed saving.
    lost = max((m.get("lost", 0) for m in g["monthly"]), default=0)
    work = history[2]
    manual_process = work.get("choice_index") == 3
    if g["business"] in ("app", "agency", "school", "ecom") and (lost or manual_process):
        if lost:
            ai_reason = (
                f"За один из месяцев бизнес не выполнил до "
                f"{counted_units(g, lost)} из-за нехватки мощности. "
                "ИИ стоит протестировать на повторяющихся задачах, "
                "не обещая автоматического роста прибыли."
            )
            ai_priority = 62
        else:
            ai_reason = (
                f"В решении «{work['choice'].strip('«»')}» "
                "вы сохранили текущий способ работы. "
                "Можно проверить, какие повторяющиеся задачи "
                "получится ускорить с помощью ИИ."
            )
            ai_priority = 51
        add("aifund", ai_priority, ai_reason)

    recommendations = [{
        "key": primary["course"],
        "name": COURSE_V8[primary["course"]][0],
        "url": COURSE_V8[primary["course"]][1],
        "why": primary["evidence"],
        "benefit": COURSE_VALUE_V11[primary["course"]],
        "primary": True,
    }]
    seen = {primary["course"]}
    for _, key, evidence in sorted(candidates, key=lambda item: -item[0]):
        if key in seen:
            continue
        recommendations.append({
            "key": key, "name": COURSE_V8[key][0], "url": COURSE_V8[key][1],
            "why": evidence, "benefit": COURSE_VALUE_V11[key],
            "primary": False,
        })
        seen.add(key)
        if len(recommendations) == 3:
            break
    assert len(recommendations) == 3, "Expected three distinct relevant courses"
    return recommendations


def subscription_reason_v12(g):
    """Explain Kурс+ without suggesting individual paid courses are included."""
    subjects = {
        "plan": "финансы",
        "growth": "продвижение",
        "negotiation": "клиентский сервис",
        "aifund": "ИИ и процессы",
    }
    topics = [subjects[item["key"]] for item in learning_paths_v12(g)]
    return (
        f"У вас возникли задачи сразу по нескольким направлениям: "
        f"{', '.join(topics)}. Если хочется учиться постепенно, "
        "посмотрите курсы и подкасты в Курс+. "
        "Состав подписки отличается от каталога отдельных платных курсов."
    )


def learning_hint_v12(g):
    """Optional, unobtrusive one-line link on two meaningful decisions."""
    if g["stage"] not in (3, 5):
        return ""
    key = "growth" if g["stage"] == 3 else "negotiation"
    name, url = COURSE_V8[key]
    short = "продвижение" if key == "growth" else "переговоры с клиентами"
    return (
        f"\n\n💡 По теме решения: "
        f'<a href="{esc(tracked_url(url, g))}">{esc(short)}</a>. '
        "Игра продолжается."
    )


def suggested_course_v10(g):
    """Keep the two-value public API, but derive it from a grounded diagnosis."""
    key = management_diagnosis_v11(g)["course"]
    return COURSE_V8[key]


def full_decision_review_v11(g):
    """An optional editorial-friendly review; not a mandatory wall of text."""
    lines = ["🔎 <b>Разбор всех шести решений</b>",
             "Так изменялись показатели учебной модели после ваших действий."]
    for h in g["history"][:ROUNDS]:
        stage = h["stage"]
        label = h["choice"].strip("«»")
        lines.extend(["", f"<b>{stage}/6 · {esc(label)}</b>"])
        note = str(h.get("consequence", "")).splitlines()[0].strip()
        if len(note) > 190:
            note = note[:187].rsplit(" ", 1)[0] + "…"
        lines.append(esc(note))
        if stage == 1:
            lines.append(f"Вложения в запуск: {rub(h.get('investment_delta', 0))}.")
        elif stage == 2:
            lines.append(f"Первый месяц: прибыль {rub(g['monthly'][0]['profit'])}.")
        else:
            delta = h.get("profit_delta")
            if delta is not None:
                if delta > 0:
                    lines.append(f"Прибыль месяца выросла на {rub(delta)}.")
                elif delta < 0:
                    lines.append(f"Прибыль месяца снизилась на {rub(abs(delta))}.")
                else:
                    lines.append("Прибыль месяца осталась прежней.")
            trust = h.get("trust_delta", 0)
            if trust:
                lines.append(f"Доверие: {'+' if trust > 0 else ''}{trust} пунктов.")
    lines.extend(["", "<i>Сравнение с прошлым месяцем показывает динамику, "
                    "а не доказывает эффект одного решения. "
                    "Полные суммы и расходы — /stats.</i>"])
    return "\n".join(lines)


def final_page_v10(g, page):
    status, _, _ = final_status_v9(g)
    diagnosis = management_diagnosis_v11(g)
    if page == "result":
        total = sum(m["profit"] for m in g["monthly"]) - g.get("crisis_expense", 0)
        style = profile_v8(g)[0]
        return (
            f"🏁 <b>{esc(sector(g)['name'])} · Итоги пяти месяцев</b>\n\n"
            f"<b>{esc(status)}</b>\n"
            f"💰 Прибыль за игру: {rub(total)}\n"
            f"💼 На счёте: {rub(g['cash'])}\n"
            f"🧭 Стиль управления: {esc(style)}\n\n"
            f"🎯 <b>Главная точка роста: {esc(diagnosis['category'])}</b>\n"
            f"{esc(diagnosis['evidence'])}\n\n"
            "Ниже — курсы под ваши решения и Курс+. "
            "Ничего дополнительно нажимать не нужно.\n"
            "<i>Цифры условные, это не прогноз для реального бизнеса.</i>"
        )
    if page == "lesson":
        return (
            "🎯 <b>Ваш персональный разбор</b>\n\n"
            f"<b>Что получилось:</b>\n{esc(diagnosis['strength'])}\n\n"
            f"<b>Что стоит улучшить · {esc(diagnosis['category'])}:</b>\n"
            f"{esc(diagnosis['evidence'])}\n\n"
            f"<b>Практический шаг:</b>\n{esc(diagnosis['next_step'])}\n\n"
            "Три курса и подписка уже показаны в финале. "
            "По желанию можно открыть разбор всех решений."
        )
    if page == "details":
        return full_decision_review_v11(g)
    if page in ("offers", "course"):
        lines = [
            "📚 <b>Ваши курсы по результатам игры</b>",
            "Три направления, которые связаны с вашими решениями. "
            "Первое — самое важное сейчас.",
        ]
        for index, item in enumerate(learning_paths_v12(g), start=1):
            name = f'<a href="{esc(tracked_url(item["url"], g))}">{esc(item["name"])}</a>'
            title = "Главная рекомендация" if index == 1 else "Дополнительно"
            lines.extend([
                "",
                f"<b>{index}. {title}</b>",
                name,
                f"<b>Почему он:</b> {esc(item['why'])}",
                f"<b>Чем поможет:</b> {esc(item['benefit'])}",
            ])
        plus_link = f'<a href="{esc(tracked_url(PLUS, g))}">Подписка Курс+</a>'
        lines.extend([
            "",
            "➕ <b>Если хочется развиваться сразу в нескольких темах</b>",
            plus_link,
            esc(subscription_reason_v12(g)),
            "",
            "🎁 <b>Промокод «Симулятор» — скидка 20% на платный контент.</b> "
            "Проверьте применимость и итоговую цену при оформлении. "
            "Состав подписки и отдельных курсов может различаться.",
            "",
            "Все ссылки активны: можно открыть нужный курс или подписку "
            "прямо из этого сообщения."
        ])
        return "\n".join(lines)
    raise ValueError("Неизвестный экран финала")


END_PAGE_CODES_V11 = {"result": "r", "lesson": "l", "details": "d", "course": "c", "offers": "o"}
END_CODE_PAGES_V11 = {v: k for k, v in END_PAGE_CODES_V11.items()}


def portable_final_v11(g, page):
    """Final buttons also survive a free Render service restart."""
    path = game_history_v10(g)
    if not g["finished"] or len(path) != ROUNDS or page not in END_PAGE_CODES_V11:
        raise ValueError("Incomplete or invalid final game")
    callback = f"end2:{g['business']}:{g['seed']}:{path}:{END_PAGE_CODES_V11[page]}"
    if len(callback.encode("utf-8")) > 64:
        raise ValueError("Final callback exceeds Telegram limit")
    return callback


def decode_final_v11(data):
    parts = data.split(":")
    if len(parts) != 5 or parts[0] != "end2":
        raise ValueError("Invalid final button")
    _, sector_key, seed_string, path, code = parts
    if sector_key not in BUSINESSES or not seed_string.isascii() or not seed_string.isdecimal():
        raise ValueError("Invalid business or seed")
    seed = int(seed_string)
    if not 0 < seed < 1000000000:
        raise ValueError("Invalid game seed")
    if len(path) != ROUNDS or any(c not in "01234" for c in path):
        raise ValueError("Invalid game history")
    if code not in END_CODE_PAGES_V11:
        raise ValueError("Invalid final page")
    return sector_key, seed, path, END_CODE_PAGES_V11[code]


def replay_finished_v11(uid, business, seed, path):
    g = create_game(uid, "new", business)
    g["seed"] = seed
    if len(path) != ROUNDS:
        raise ValueError("Invalid final history")
    for digit in path:
        index = int(digit)
        if not 0 <= index < len(stage_choices(g)):
            raise ValueError("Invalid final decision")
        apply_action(g, index)
    if not g["finished"] or len(g["history"]) != ROUNDS:
        raise ValueError("Game not finished")
    return g


def final_keyboard_v10(g, page, bot_username=None):
    if page == "result":
        buttons = [
            [InlineKeyboardButton("Подробный разбор игры",
                                  callback_data=portable_final_v11(g, "lesson"))],
            [InlineKeyboardButton("Курсы и Курс+",
                                  callback_data=portable_final_v11(g, "offers"))],
        ]
        if bot_username:
            url = "https://t.me/share/url?" + urlencode({
                "url": f"https://t.me/{bot_username}",
                "text": f"Я прошёл бизнес-симулятор Альфа-Курса: "
                        f"{final_status_v9(g)[0]}. А какой результат будет у вас?",
            })
            buttons.append([InlineKeyboardButton("Поделиться результатом", url=url)])
        return InlineKeyboardMarkup(buttons)
    if page == "lesson":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("Разбор всех 6 решений",
                                  callback_data=portable_final_v11(g, "details"))],
            [InlineKeyboardButton("Курсы под мои решения",
                                  callback_data=portable_final_v11(g, "offers"))],
            [InlineKeyboardButton("К результату",
                                  callback_data=portable_final_v11(g, "result"))],
        ])
    if page == "details":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("Мои курсы и Курс+",
                                  callback_data=portable_final_v11(g, "offers"))],
            [InlineKeyboardButton("К персональному разбору",
                                  callback_data=portable_final_v11(g, "lesson"))],
        ])
    if page in ("offers", "course"):
        buttons = [
            [InlineKeyboardButton(
                f"{index}. Открыть курс" if index > 1 else "1. Главный курс",
                url=tracked_url(item["url"], g)
            )]
            for index, item in enumerate(learning_paths_v12(g), start=1)
        ]
        buttons += [
            [InlineKeyboardButton("Курс+ — посмотреть подписку",
                                  url=tracked_url(PLUS, g))],
            [InlineKeyboardButton("Разобрать все мои решения",
                                  callback_data=portable_final_v11(g, "details"))],
            [InlineKeyboardButton("Сыграть заново", callback_data="reset")],
        ]
        return InlineKeyboardMarkup(buttons)
    raise ValueError("Неизвестный экран финала")


def final_messages_v8(g):
    """Compatible three-message export for checks and editorial review."""
    return [final_page_v10(g, name) for name in ("result", "lesson", "offers")]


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
        "Шесть решений, пять игровых месяцев и последствия ваших действий.\n"
        "В конце получите разбор, несколько курсов по своим решениям и варианты обучения в Курс+.\n\n"
        "<b>Какой бизнес возьмёте под управление?</b>",
        parse_mode=ParseMode.HTML, reply_markup=industry_keyboard()
    )

async def newgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    games = context.application.bot_data["games"]
    previous = games.pop(update.effective_user.id, None)
    if previous:
        context.user_data.setdefault("retired_game_seeds", set()).add(previous["seed"])
        save_games(games)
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
        "и деньги на счёте. После некоторых решений будут короткие подсказки. "
        "В финале сразу покажем результат, три курса с обоснованием и подписку Курс+. "
        "Подробный разбор всех решений можно открыть отдельно.",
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
        previous = games.pop(uid, None)
        if previous:
            context.user_data.setdefault("retired_game_seeds", set()).add(previous["seed"])
            save_games(games)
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
    elif data.startswith(("end2:", "end:")):
        if data.startswith("end2:"):
            try:
                business, nonce, path, page = decode_final_v11(data)
            except ValueError:
                return await q.message.reply_text(
                    "Кнопка финала устарела. Откройте новую игру через /newgame."
                )
            if nonce in context.user_data.get("retired_game_seeds", set()):
                return await q.message.reply_text(
                    "Вы уже начали другую игру. Откройте актуальную через /start."
                )
            if g and (g["business"] != business or g["seed"] != nonce):
                return await q.message.reply_text(
                    "Это итог предыдущей игры. Актуальную можно открыть через /start."
                )
            if (not g or not g.get("finished") or game_history_v10(g) != path):
                try:
                    g = replay_finished_v11(uid, business, nonce, path)
                except (KeyError, ValueError, AssertionError, IndexError):
                    LOG.exception("Could not restore finished game from Telegram button")
                    return await q.message.reply_text(
                        "Не удалось восстановить результат. Начните новую игру через /newgame."
                    )
                games[uid] = g
                save_games(games)
                LOG.info("Recovered completed game from final button: business=%s", business)
        else:
            # Existing end: buttons lack a replay token. Preserve them if the
            # finished game is still available.
            if not g or not g.get("finished"):
                return await q.message.reply_text(
                    "Не удалось найти сохранённый финал этой игры. "
                    "В новых прохождениях результаты сохраняются в кнопках."
                )
            page = data.split(":", 1)[1]
        if page not in ("result", "lesson", "details", "course", "offers"):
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
    elif data.startswith(("v10:", "act:")):
        if data.startswith("v10:"):
            try:
                business, nonce, path, ix = decode_action_v10(data)
            except ValueError:
                return await q.message.reply_text("Эта кнопка устарела. Откройте игру через /start.")

            if nonce in context.user_data.get("retired_game_seeds", set()):
                return await q.message.reply_text(
                    "Вы уже начали новую игру. Используйте кнопки в последнем сообщении."
                )
            if g and (g["business"] != business or g["seed"] != nonce):
                return await q.message.reply_text(
                    "Это кнопка из другой партии. Продолжите актуальную игру через /start."
                )

            # If the Render filesystem was reset, recover the entire game from
            # the previous answers held in the Telegram button itself.
            if not g or g["stage"] < len(path):
                try:
                    g = replay_action_v10(uid, business, nonce, path)
                except (ValueError, IndexError, AssertionError, KeyError):
                    LOG.exception("Cannot replay v10 callback")
                    return await q.message.reply_text(
                        "Не удалось восстановить игру. Начните новую через /newgame."
                    )
                games[uid] = g
                save_games(games)
                LOG.info("Recovered v10 game from callback: sector=%s stage=%s", business, g["stage"])
            else:
                if game_history_v10(g)[:len(path)] != path:
                    return await q.message.reply_text(
                        "Эта кнопка относится к другой цепочке решений. Откройте /start."
                    )
                if g["stage"] > len(path):
                    try:
                        await q.edit_message_reply_markup(reply_markup=None)
                    except BadRequest:
                        pass
                    if g["finished"]:
                        return await q.message.reply_text(
                            final_page_v10(g, "result"),
                            parse_mode=ParseMode.HTML,
                            reply_markup=final_keyboard_v10(g, "result"),
                        )
                    await q.message.reply_text("Этот выбор уже учтён. Показываю актуальный раунд.")
                    return await send_scene(q.message, g)
            stage = len(path)
        else:
            # Buttons from v9 / the first v10 deployment did not carry enough
            # history to recover a game after a Render restart.
            if not g:
                return await q.message.reply_text(
                    "После перезапуска сервиса сохранение старой игры недоступно. "
                    "Новые игры восстанавливаются автоматически. Начните через /newgame.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("Начать игру", callback_data="reset")]
                    ]),
                )
            if g["finished"]:
                return await q.message.reply_text(
                    final_page_v10(g, "result"),
                    parse_mode=ParseMode.HTML,
                    reply_markup=final_keyboard_v10(g, "result"),
                )
            try:
                fields = data.split(":")
                if len(fields) != 4:
                    return
                _, stage_s, ix_s, nonce_s = fields
                stage, ix = int(stage_s), int(ix_s)
                if nonce_s != str(g["seed"]):
                    return await q.message.reply_text(
                        "Это кнопка от другой игры. Актуальная игра доступна через /start."
                    )
            except (ValueError, TypeError):
                return

        if g["finished"]:
            return await q.message.reply_text(
                final_page_v10(g, "result"),
                parse_mode=ParseMode.HTML,
                reply_markup=final_keyboard_v10(g, "result"),
            )
        if stage != g["stage"]:
            return await q.message.reply_text("Этот выбор уже обработан. Продолжите через /start.")
        choices = stage_choices(g)
        if not 0 <= ix < len(choices):
            return
        try:
            await q.edit_message_reply_markup(reply_markup=None)
        except BadRequest:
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
            # No gate: show every relevant course and Kурс+ immediately,
            # with visible justifications and direct purchase/catalog links.
            await q.message.reply_text(
                final_page_v10(g, "offers"),
                parse_mode=ParseMode.HTML,
                reply_markup=final_keyboard_v10(g, "offers"),
                disable_web_page_preview=True,
            )
            LOG.info("funnel_v12: immediate_offers sector=%s courses=%s plus=yes",
                     g["business"], ",".join(r["key"] for r in learning_paths_v12(g)))
        else:
            await q.message.reply_text(outcome, parse_mode=ParseMode.HTML)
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
    # The full gameplay audit runs in GitHub Actions. Do not block webhook
    # registration for ~40 seconds during Render cold starts.
    if os.getenv("RUN_STARTUP_SMOKECHECK") == "1" or os.getenv("RUN_FULL_SMOKECHECK") == "1":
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
