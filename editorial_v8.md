# Бизнес-симулятор Альфа-Курса — редакторская выгрузка v8 (актуальная)

Дата: 30.10.2026. Подписка Курс+: **100+ курсов и подкастов**. Промокод **Симулятор** автоматически передаётся в URL, UTM-контент зависит от выбранного бизнеса. 

**Для редакции:** ниже исходные тексты с динамическими подстановками (например, `{rub(...)}`). Заменяйте только слова, сохраняйте переменные в фигурных скобках. При редактуре штрафов и чисел одновременно нужно менять игровую механику.

**Как читать:** шесть основных решений, плюс седьмое кризисное событие. У каждого основного решения теперь четыре варианта: три базовых и один рискованный, который приводит к дополнительным потерям. В конце — диагностика, финансы, персональные подборки и изображения с результатами.

## Бизнесы и отраслевые сценарии

```python
BUSINESSES = {
    "coffee": {
        "icon": "☕", "name": "Кофейня", "story": "Твой первый собственный уголок на оживлённой улице. Аренда подписана, оборудование уже стоит.",
        "owner": "Ты управляешь кофейней и собираешься перезапустить самое важное предложение.",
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
        "icon": "👕", "name": "Магазин одежды", "story": "Ты открыл небольшую точку и страницу магазина. Первая партия товара уже на складе.",
        "owner": "Твой магазин одежды работает, но ты решил переосмыслить ассортимент и экономику.",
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
        "icon": "💇", "name": "Студия красоты", "story": "Ты арендовал студию и собрал первых мастеров. Календарь записей только начал заполняться.",
        "owner": "У тебя уже есть студия; ты перезапускаешь ключевую услугу, чтобы улучшить прибыльность.",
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
        "icon": "📦", "name": "Интернет-магазин", "story": "Сайт готов, коробки ждут отправки, и ты скоро получишь первые заказы.",
        "owner": "Ты управляешь интернет-магазином и меняешь главную товарную линейку.",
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
        "icon": "🎓", "name": "Онлайн-школа", "story": "Ты собрал первую программу и ждёшь первых учеников. Эксперты готовы проводить занятия.",
        "owner": "Твоя школа уже обучает людей; теперь ты обновляешь основной образовательный продукт.",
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
        "icon": "💻", "name": "Digital-агентство", "story": "Ты собрал небольшую команду, и теперь нужно превратить первые переговоры в оплаченные проекты.",
        "owner": "Агентство работает, но ты заново выбираешь главное предложение для клиентов.",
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
        "icon": "🍕", "name": "Доставка еды", "story": "Кухня готова принимать заказы, в приложении уже появились первые просмотры меню.",
        "owner": "Твоя доставка еды работает; ты тестируешь новую основу меню.",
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
        "icon": "🚀", "name": "IT-сервис", "story": "Твой сервис запущен. Первые пользователи зарегистрировались, но платить готовы не все.",
        "owner": "У твоего IT-сервиса уже есть пользователи; ты пересобираешь платный тариф.",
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


```

## Базовые варианты и последствия

```python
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



```

## Рискованные варианты всех шести решений

```python
# Fourth options are intentionally attractive shortcuts with measurable downside.
RISK_CHOICES = [
    ("Запустить сразу три продукта без тестов", "Ставка на всё: расширение ассортимента, запуск и маркетинг разом. Риск кассового разрыва.",
     125000, -7, "plan", "Сразу три направления вместо проверки одного: списано 125 000 ₽ на спешные запуски. Команда распылилась, спрос остался под вопросом."),
    ("Снизить цену ниже себестоимости ради охвата", "Громкая акция привлечёт покупателей, но каждый заказ станет убыточным.",
     18000, -9, "plan", "Ты купил быстрый интерес за 18 000 ₽, а цена опустилась ниже прямых затрат. Теперь каждый новый заказ увеличивает убыток."),
    ("Игнорировать претензии и гнать новые продажи", "Проблемы сервиса скрыты, пока реклама работает.",
     47000, -18, "negotiation", "Ты не решил проблему клиентов. Возвраты и компенсации стоили 47 000 ₽, доверие заметно упало."),
    ("Залить весь бюджет в рекламу без проверки воронки", "Много трафика сегодня — необязательно много прибыльных заказов завтра.",
     135000, -7, "growth", "135 000 ₽ ушли на рекламный всплеск без проверки мощностей. Заказы появились, но часть потеряна из-за перегрузки."),
    ("Сократить команду на пике заказов", "Сиюминутная экономия за счёт скорости и качества исполнения.",
     38000, -21, "agents", "Экономия на людях обернулась 38 000 ₽ компенсаций и проваленными сроками. Мощность бизнеса снизилась."),
    ("Занять максимум и удвоить рекламу без модели окупаемости", "Быстрые деньги и рост, но выплаты останутся даже при падении спроса.",
     115000, -11, "turnaround", "Ты взял на себя новые обязательства и срочно потратил 115 000 ₽. Спрос вырос слабее ожиданий, а долг никуда не делся."),
]
GOOD_STRATEGY = {
    0: [("strategy","product"),("strategy","test"),("strategy","niche")],
    1: [("finance","price_test"),("finance","unit_economics"),("strategy","value")],
    2: [("customers","service"),("customers","retention"),("growth","discount")],
    3: [("growth","ads"),("growth","partnership"),("customers","retention")],
    4: [("team","hiring"),("team","automation"),("finance","lean")],
    5: [("growth","scale"),("finance","margin"),("finance","credit"),("strategy","steady")],
}

```

## Бонусные кризисы

```python
SURPRISES = [
 ("Поставка сорвалась", "🚨 Поставщик подвёл прямо перед наплывом заказов. Клиенты ждут — твой ход?",
  [("Честно предупредить и предложить замену", -18000, 8, "negotiation", "care", "Успел объясниться и предложил альтернативу: клиенты остались, но срочная закупка стоила 18 000 ₽."),
   ("Закупить любой ценой", -72000, 1, "plan", "impulsive", "Товар приехал вовремя, но аварийная закупка съела 72 000 ₽. Скорость не всегда равна прибыли."),
   ("Ничего не говорить", -95000, -19, "turnaround", "avoid", "Покупатели потребовали возвраты и компенсации. Потери 95 000 ₽ плюс репутационный урон.")]),
 ("Негативный пост стал вирусным", "📱 Клиент выложил жалобу, её активно пересылают. Как спасёшь репутацию?",
  [("Разобраться и исправить публично", -22000, 10, "negotiation", "care", "Компенсировал ошибку и показал ответственность. Минус 22 000 ₽, но доверие растёт."),
   ("Купить хвалебные отзывы", -42000, -22, "growth", "impulsive", "Накрутку заметили. Бюджет 42 000 ₽ пропал, а аудитория перестала верить отзывам."),
   ("Удалить жалобу и молчать", -68000, -16, "turnaround", "avoid", "История разгорелась сильнее: отмены и возвраты обошлись в 68 000 ₽.")]),
 ("Крупный клиент просит срочный заказ", "🎯 Большой заказ может удвоить выручку, но срок нереалистичен. Что обещаешь?",
  [("Предложить пилот и честный срок", -15000, 7, "plan", "care", "Согласовал пилот. Подготовка стоила 15 000 ₽, зато не сорвал обещание."),
   ("Согласиться на всё без расчёта", -110000, -15, "plan", "impulsive", "Не вывезли объём: штрафы и переделки — 110 000 ₽."),
   ("Сразу отказаться", 0, -2, "negotiation", "avoid", "Денег не потерял, но упустил шанс проверить новые возможности.")])
]

```

## Каталог материалов и рекомендации

```python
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
        return ("Азартный ускоритель", "Ты умеешь действовать быстро и не боишься запусков.",
                f"Ты выбрал {risk_count} рискованных коротких пути. Оценивай сценарий потерь до каждой крупной ставки.",
                ["plan","turnaround"])
    strongest = max(("finance","growth","customers","team","strategy"), key=lambda k:scores[k])
    mapping = {
      "finance": ("Хранитель экономики", "Ты следишь за ценой решений и денежным запасом.",
                  "Добавь тесты спроса и не путай прибыль с деньгами на счёте.",["plan","tax"]),
      "growth": ("Драйвер роста", "Ты пробуешь новые способы находить покупателей.",
                 "Сопоставляй рекламные расходы с маржой и пропускной способностью.",["growth","ai"]),
      "customers": ("Клиентоцентричный лидер", "Ты инвестируешь в качество и доверие.",
                    "Проверь, окупаются ли сервисные инициативы повторными заказами.",["negotiation","growth"]),
      "team": ("Системный управленец", "Ты думаешь о процессах и возможностях команды.",
               "Ставь измеримые цели автоматизации, чтобы система помогала росту.",["agents","master"]),
      "strategy": ("Архитектор бизнеса", "Ты выбираешь стратегию и оцениваешь разные пути.",
                   "Переводи гипотезы в короткие тесты и финансовые планы.",["plan","ai"]),
    }
    title,strong,develop,courses = mapping[strongest]
    crisis = h[-1] if len(h) == 7 else None
    if crisis and crisis.get("risky"):
        develop += " В кризисе ты выбрал рискованный ход — продумай альтернативы заранее."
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
            add(keys[0],2,"Развивает направление, которое ты выбрал в игре")
    if g["cash"] < g["capital"]*.35 or g.get("debt",0):
        add("turnaround",9,"Ты потерял финансовый запас или привлёк заёмные средства")
        add("plan",6,"Нужен финансовый сценарий и расчёт точек риска")
    for key in INDUSTRY_COURSES_V8.get(g["business"],[]):
        add(key,4,"Связано со спецификой выбранного бизнеса")
    for key in profile_v8(g)[3]:
        add(key,3,"Подходит твоему управленческому профилю")
    ordered=sorted(points,key=lambda k:(-points[k],k))
    g["_recommend_reasons"] = why
    return ordered[:3]

def visual_v8(g):
    """Readable compact snapshot when graphics are not available."""
    m=g.get("monthly",[])
    cash=g["cash"]; start=max(1,g["capital"])
    bar=lambda v: "🟩"*max(0,min(10,int(v*10)))+"⬜"*max(0,10-max(0,min(10,int(v*10))))
    reserve=bar(max(0,cash)/start)
    trust=bar(g["trust"]/95)
    if not m:
        return f"💰 Запас денег  {reserve}\n🤝 Доверие       {trust}"
    values=[x["profit"] for x in m]
    lo,hi=min(values),max(values)
    graph="".join("▁▂▃▄▅▆▇█"[min(7,int((v-lo)*7/(hi-lo)))] if hi>lo else "▄" for v in values)
    last=m[-1]
    return (f"📊 <b>Пульс бизнеса</b>\n"
            f"💰 Денежный запас {reserve}\n"
            f"🤝 Доверие              {trust}\n"
            f"📈 Прибыль 1–{len(m)} мес.: {graph}\n"
            f"{'🟢' if last['profit']>=0 else '🔴'} За месяц: {rub(last['profit'])} · "
            f"Заказов: {last['orders']}/{last['demand']}")

# Fourth options are intentionally attractive shortcuts with measurable downside.
RISK_CHOICES = [
    ("Запустить сразу три продукта без тестов", "Ставка на всё: расширение ассортимента, запуск и маркетинг разом. Риск кассового разрыва.",
     125000, -7, "plan", "Сразу три направления вместо проверки одного: списано 125 000 ₽ на спешные запуски. Команда распылилась, спрос остался под вопросом."),
    ("Снизить цену ниже себестоимости ради охвата", "Громкая акция привлечёт покупателей, но каждый заказ станет убыточным.",
     18000, -9, "plan", "Ты купил быстрый интерес за 18 000 ₽, а цена опустилась ниже прямых затрат. Теперь каждый новый заказ увеличивает убыток."),
    ("Игнорировать претензии и гнать новые продажи", "Проблемы сервиса скрыты, пока реклама работает.",
     47000, -18, "negotiation", "Ты не решил проблему клиентов. Возвраты и компенсации стоили 47 000 ₽, доверие заметно упало."),
    ("Залить весь бюджет в рекламу без проверки воронки", "Много трафика сегодня — необязательно много прибыльных заказов завтра.",
     135000, -7, "growth", "135 000 ₽ ушли на рекламный всплеск без проверки мощностей. Заказы появились, но часть потеряна из-за перегрузки."),
    ("Сократить команду на пике заказов", "Сиюминутная экономия за счёт скорости и качества исполнения.",
     38000, -21, "agents", "Экономия на людях обернулась 38 000 ₽ компенсаций и проваленными сроками. Мощность бизнеса снизилась."),
    ("Занять максимум и удвоить рекламу без модели окупаемости", "Быстрые деньги и рост, но выплаты останутся даже при падении спроса.",
     115000, -11, "turnaround", "Ты взял на себя новые обязательства и срочно потратил 115 000 ₽. Спрос вырос слабее ожиданий, а долг никуда не делся."),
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
        return ("Почему сработало плохо: ты выбрал быстрый эффект без проверки последствий. "
                "Текущая стоимость ошибки видна в резервах, а потеря доверия может сократить и будущие заказы. "
                "В следующий раз сначала оцени худший сценарий и протестируй решение на малом объёме.")
    guidance = {
      "strategy":"Сильная гипотеза начинается с проверки спроса: кто купит продукт и почему именно сейчас?",
      "finance":"Полезно смотреть не только на оборот, но и на маржу заказа, постоянные расходы и денежный запас.",
      "customers":"Реакция клиента влияет на повторные покупки: сервис и доверие имеют отложенный эффект.",
      "growth":"Проверяй не только количество лидов, но и то, успевает ли бизнес обслужить дополнительный спрос.",
      "team":"Люди и процессы увеличивают мощность, но требуют ресурсов и времени на адаптацию.",
      "resilience":"Кризис показывает, как ты действуешь под давлением: сберегаешь доверие или покупаешь скорость любой ценой.",
    }
    return guidance.get(category, "Оцени последствия решения и выбери одну метрику для проверки гипотезы.")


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
    d.text((58,48),"АЛЬФА-КУРС  /  БИЗНЕС-СИМУЛЯТОР",font=regular,fill="#c4c9d5")
    d.text((58,96),f"Твой бизнес · {sector(g)['name']}",font=bold,fill="#ffffff")
    d.line((58,162,900,162),fill="#464b58",width=2)
    d.text((58,188),"ДЕНЬГИ НА СЧЁТЕ",font=regular,fill="#b8c0ce")
    d.text((58,228),rub(g["cash"]),font=large,fill="#ffffff" if g["cash"]>=0 else "#ff767b")
    d.text((520,188),"ДОВЕРИЕ КЛИЕНТОВ",font=regular,fill="#b8c0ce")
    trust=max(0,min(1,g["trust"]/95))
    d.rounded_rectangle((522,239,880,270),radius=14,fill="#454a55")
    if trust>0:
        d.rounded_rectangle((522,239,522+max(27,int(358*trust)),270),radius=14,fill="#ff3157")
    d.text((520,286),f"{g['trust']} / 95",font=regular,fill="#ffffff")
    m=g.get("monthly",[])
    d.text((58,355),"РЕЗУЛЬТАТ ПО МЕСЯЦАМ",font=regular,fill="#c4c9d5")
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
    marker1="\n🎬 <b>История решений и последствия</b>"
    marker2="\n📚 <b>Твоя персональная подборка</b>"
    if marker1 not in content or marker2 not in content:
        raise ValueError("Final sections are missing")
    head,after=content.split(marker1,1)
    _,tail=after.split(marker2,1)
    sections=[head]
    history=g["history"]
    for i in range(0,len(history),2):
        group=history[i:i+2]
        body=["🎬 <b>Как ты принимал решения</b>"]
        for h in group:
            body.extend(("",f"<b>{h['stage']}. {esc(h['choice'])}</b>",
                         "↳ "+esc(h["consequence"]),
                         "💡 "+esc(h.get("learning",""))))
        sections.append("\n".join(body))
    sections.append("📚 <b>Твоя персональная подборка</b>"+tail)
    if any(len(x)>4096 for x in sections):
        raise ValueError("One of the final summary sections exceeds Telegram limit")
    return sections


```

## Экономика и последствия

```python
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
        add_history(game, p[0], f"Ты вложил {rub(p[4])} в подготовку продукта. Теперь каждый оплаченный {b['customer']} приносит цену за вычетом себестоимости.", "start", p[4])
    elif step == 1:
        name, mult, demand_mult, explanation = PRICE_CHOICES[index]
        game["price"] = max(10, int(round(game["price"] * mult / 10)) * 10)
        game["price_factor"] = demand_mult
        add_history(game, name, explanation, "finance")
    elif step == 2:
        action = FEEDBACK_CHOICES[index][1]
        if action == "service":
            spend(game, 28000); game["trust"] += 13; game["goodwill"] *= 1.085
            explanation = "Ты потратил 28 000 ₽: доверие выросло, а эффект повторных рекомендаций останется в следующих месяцах."
            topic = "service"
        elif action == "loyalty":
            spend(game, 22000); game["trust"] += 6; game["retention"] *= 1.16
            explanation = "22 000 ₽ ушли на возвращаемость. Новые покупки появляются не сразу, но эффект работает и дальше."
            topic = "marketing"
        else:
            spend(game, 20000); game["price"] = max(10, int(round(game["price"] * .95 / 10)) * 10)
            game["goodwill"] *= 1.24; game["trust"] -= 2
            explanation = "Акция стоила 20 000 ₽, снизила цену и подняла интерес. Смотри, насколько выросла именно прибыль."
            topic = "finance"
        add_history(game, FEEDBACK_CHOICES[index][0], explanation, topic)
    elif step == 3:
        action = MARKETING_CHOICES[index][1]
        if action == "ads":
            game["month_marketing"] = 65000; game["month_boost"] = 1.42
            explanation = "Ты покупаешь дополнительный спрос за 65 000 ₽. Если команда не вывезет заказы, часть вложения не окупится."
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
            explanation = "Ты оптимизировал работу за 8 000 ₽. Постоянные расходы снизились на 15 000 ₽, но мощность немного сократилась."
            topic = "finance"
        add_history(game, CAPACITY_CHOICES[index][0], explanation, topic)
    elif step == 5:
        action = FINAL_CHOICES[index][1]
        if action == "grow":
            game["month_marketing"] = 85000; game["month_boost"] = 1.55
            explanation = "Ты вложил 85 000 ₽ в продвижение и попытался резко поднять продажи. Результат зависит от маржи и мощности."
            topic = "marketing"
        elif action == "margin":
            spend(game, 23000); game["cogs"] = max(1, int(round(game["cogs"] * .88)))
            game["month_boost"] = .99
            explanation = "За 23 000 ₽ ты улучшил закупки и процессы. Себестоимость заказа снизилась на 12%."
            topic = "finance"
        elif action == "loan":
            game["cash"] += 160000; game["debt"] += 176000
            game["month_marketing"] = 95000; game["month_boost"] = 1.64
            explanation = "Ты привлёк 160 000 ₽ и потратил 95 000 ₽ на рост. В будущем нужно вернуть 176 000 ₽: деньги на счёте — ещё не прибыль."
            topic = "money"
        else:
            game["month_marketing"] = 10000; game["month_boost"] = 1.07
            game["trust"] += 4
            explanation = "Ты сохранил запас и вложил 10 000 ₽ в точечные коммуникации. Рост спокойнее, зато риск меньше."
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



```

## Вопросы и живые истории

```python
def scene(g):
    b = sector(g)
    s = g["stage"]
    if s == 0:
        narrative = b["story"] if g["experience"] == "new" else b["owner"]
        return ("Неделя 0 · Идея", "На чём будешь зарабатывать?",
                f"{narrative}\n\nНа руках {rub(g['capital'])}. "
                "Часть уйдёт на подготовку продукта, остальное должно покрыть работу бизнеса. "
                "Ты можешь строить массовое предложение, продавать средний чек или идти в премиум.")
    if s == 1:
        p = product(g)
        return ("Неделя 2 · Первые расчёты", "Какую цену поставишь?",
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
                "У тебя есть три понятных пути: качество, повторные продажи или новый поток покупателей.")
    if s == 3:
        prev = g["monthly"][-2]
        dynamics = (f"Заказов стало на {last['orders']-prev['orders']} больше. " if last['orders'] >= prev['orders']
                    else f"Заказов стало на {prev['orders']-last['orders']} меньше. ")
        dynamics += ("Прибыль выросла." if last["profit"] > prev["profit"]
                     else "Но прибыль не выросла: рост заказов не всегда означает рост заработка.")
        return ("Месяц 2 · Клиенты", "Куда направишь маркетинговый бюджет?",
                f"Твоё решение отразилось на цифрах. {dynamics} На счёте {rub(g['cash'])}. "
                f"Сейчас {b['channel']} приводят интерес, но {b['product_note']}.\n\n"
                "Можно купить быстрый спрос, договориться с партнёрами или вернуть тех, кто уже покупал. "
                "Реклама — расход, а не гарантия прибыли.")
    if s == 4:
        prev = g["monthly"][-2]
        spending = last["marketing"]
        if last["lost"]:
            hook = f"После вложений в привлечение спрос вырос, но ты не выполнил {last['lost']} заказов. Люди пишут, что {b['team']} не справляются."
        elif last["profit"] < prev["profit"] and spending:
            hook = f"Внимания к бизнесу стало больше, но реклама за {rub(spending)} не улучшила прибыль этого месяца."
        else:
            hook = f"{b['team'].capitalize()} работают без перегруза. Продажи идут, и теперь можно улучшить всю систему."
        return ("Месяц 3 · Управление", "Что делать с ресурсами компании?",
                f"{hook}\n\nНа счёте {rub(g['cash'])}. Постоянные расходы — {rub(g['fixed'])} каждый месяц, "
                f"мощность — {g['capacity']} {b['unit']}. Можно нанять людей, вложиться в процессы или оставить бизнес компактным.")
    if s == 5:
        change = "выросла" if g["monthly"][-1]["revenue"] > g["monthly"][-2]["revenue"] else "не выросла"
        return ("Месяц 4 · Точка выбора", "Какой будет твоя стратегия?",
                f"Прошло четыре месяца. Последняя выручка {change}, прибыль последнего месяца — "
                f"{rub(last['profit'])}. На счёте {rub(g['cash'])}.\n\n"
                "Появился шанс ускориться. Но рост может потребовать денег раньше, чем принесёт прибыль. "
                "В последний месяц ты можешь инвестировать свои деньги, улучшить экономику, привлечь кредит или укрепить запас.")
    if s == 6:
        title, context, _ = event_v8(g)
        return ("Сюрприз · финальный раунд", title, context)
    raise ValueError("Finished")



```

## Финальный отчёт и сообщения

```python
def final_text(g):
    r = ending(g)
    style, strong, improve, tags = profile_v8(g)
    lines = [
        "🏁 <b>Твоя бизнес-история: финал</b>",
        f"{sector(g)['icon']} <b>{esc(sector(g)['name'])}</b> · 7 решений · 5 месяцев",
        "", "🧭 <b>Твой стиль управления</b>",
        f"<b>{esc(style)}</b>",
        f"💪 <b>Сильная сторона:</b> {esc(strong)}",
        f"🎯 <b>Что подтянуть:</b> {esc(improve)}",
        "", visual_v8(g),
        f"💰 Деньги на счёте: <b>{rub(g['cash'])}</b>",
        f"📊 Выручка за пять месяцев: {rub(r['revenue'])}",
        f"📉 Итоговая прибыль (с учётом кризиса): {rub(r['profit'])}",
        f"💳 Непогашенный долг: {rub(g['debt'])}",
        f"🧾 Упущенные заказы: {r['lost']}",
        f"🎲 Потери на неожиданном событии: {rub(g.get('crisis_expense',0))}",
        "", "🎬 <b>История решений и последствия</b>",
    ]
    for h in g["history"]:
        lines.extend([f"<b>{h['stage']}. {esc(h['choice'])}</b>", "↳ "+esc(h["consequence"]), "💡 "+esc(h.get("learning",""))])
    lines.extend(["", "📚 <b>Твоя персональная подборка</b>",
                  "Материалы выбраны по твоим решениям, ошибкам и стилю управления."])
    for key in picks_v8(g):
        name, url = COURSE_V8[key]
        lines.append(f"• <a href=\"{esc(tracked_url(url,g))}\">{esc(name)}</a> — {esc(g.get('_recommend_reasons',{}).get(key,'Для развития навыков управления'))}")
    lines.extend([
        f"• <a href=\"{esc(tracked_url(PLUS,g))}\">Подписка Курс+: 100+ курсов и подкастов</a>",
        "", "🎁 <b>Твой бонус</b>",
        f"По ссылкам выше автоматически применяется промокод <code>{PROMO}</code> на скидку 20%.",
        "", "<i>Это учебная игра. Финансовые показатели — модель, а не прогноз.</i>",
    ])
    return "\n".join(lines)



```
