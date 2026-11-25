"""Transparent, educational coffee shop financial model.

All amounts are illustrative RUB assumptions for a small takeaway coffee shop.
No claim is made that the amounts represent actual market prices.
Expenses are booked once and cash reconciles with operating result and capex.
"""
PRODUCTS = [
    {"name":"Кофе с собой", "price":260,"costs":[("Кофейные зёрна",31),("Молоко и сахар",36),("Стакан и крышка",17)],
     "setup":[("Кофемолка и допоборудование",45000),("Вывеска и меню",15000)],"base":830},
    {"name":"Кофе + завтрак", "price":390,"costs":[("Кофе и молоко",45),("Ингредиенты завтрака",85),("Упаковка и расходники",20)],
     "setup":[("Гриль для завтраков",45000),("Холодильник и хранение",25000),("Посуда и инвентарь",15000)],"base":620},
    {"name":"Авторские напитки", "price":490,"costs":[("Кофе, сиропы, фрукты",125),("Молоко и топпинги",60),("Стакан и расходники",25)],
     "setup":[("Профессиональный блендер",65000),("Холодильная витрина",35000),("Инвентарь бариста",10000)],"base":550},
]
FIXED = [("Аренда точки",55000),("Зарплата бариста",72000),("Коммунальные услуги",12000),("Касса, связь и учёт",6000)]
INITIAL_CASH = 650000
MONTH_CAPACITY = 1120

def fmt(v):
    return f"{int(round(v)):,}".replace(",", " ") + " ₽"

def item_lines(items):
    return "\n".join(f"• {title}: {fmt(amount)}" for title,amount in items)

def init(g):
    g.update({"capital":INITIAL_CASH,"cash":INITIAL_CASH,"fixed":sum(v for _,v in FIXED),
              "capacity":MONTH_CAPACITY,"coffee_setup":[],"coffee_costs":[],"coffee_log":[],
              "coffee_demand_base":0,"coffee_demand_multiplier":1.0,"coffee_extra_orders":0,
              "coffee_month_costs":[],"coffee_capex":0,"coffee_running_costs":list(FIXED),
              "coffee_next_price_adjustment":0,"coffee_last_extra":[],"coffee_promo_rate":0.0,
              "coffee_current_product":None,"coffee_month_count":0,"coffee_trust_modifier":0,
              "coffee_story_version":4,"coffee_choices":[],
              "coffee_customer_monthly_orders":0,
              "coffee_growth_daily":0,"coffee_growth_monthly_cost":0,
              "coffee_cash_open":INITIAL_CASH,"coffee_month1_checked":False,"coffee_loyalty_multiplier":1.0,"coffee_loyalty_monthly_cost":0,
              "coffee_month_risks":[],"monthly":[],"history":[],"stage":0,"finished":False,
              "trust":56,"price":0,"cogs":0,"product":-1,"debt":0,
              "investments":0,"crisis_expense":0})

def snapshot(g):
    return {"cash":g["cash"],"profit":sum(m["profit"] for m in g["monthly"]),
            "capex":g["investments"],"trust":g["trust"],"orders":sum(m["orders"] for m in g["monthly"])}

# A district campaign can pay back within the simulated month if the café has capacity.
EDITORIAL_CAMPAIGN_COSTS = (12000, 7500, 4000)


def options(g):
    stage=g["stage"]
    if stage==0: return [p["name"] for p in PRODUCTS]
    if stage==1:
        p=PRODUCTS[g["product"]]
        prices=[round(p["price"]*.9/10)*10,p["price"],
                round(p["price"]*1.17/10)*10,round(p["price"]*.8/10)*10]
        return [f"Указать цену {fmt(x)}" for x in prices]
    if stage==2:
        return ["Провести дегустацию у офисов — 12 000 ₽",
                "Запустить клуб гостей — 9 000 ₽ в месяц",
                "Открыть отдельную выдачу — 10 000 ₽",
                "Пока работать без изменений"]
    if stage==3:
        return ["Арендовать холодильник и вызвать мастера",
                "Купить новый холодильник",
                "Закрыться на день и списать продукты"]
    if stage==4:
        return ["«Подключим предзаказ»",
                "«Организуем доставку в офис»",
                "«Подготовлю заказ к 9:00»",
                "«Пока не принимаем заказы для офисов»"]
    if stage==5:
        if g.get("editorial_flow"):
            district, offices, guests = EDITORIAL_CAMPAIGN_COSTS
            return [
                f"Реклама рядом с кофейней — {fmt(district)}",
                f"Купоны в соседних офисах — {fmt(offices)}",
                f"СМС постоянным гостям — {fmt(guests)}",
                "Сохранить рекламный бюджет",
            ]
        return ["Реклама рядом с кофейней — 30 000 ₽",
                "Купоны в соседних офисах — 15 000 ₽",
                "СМС постоянным гостям — 8 000 ₽",
                "Оставить продажи без рекламы",
                "Реклама по городу — 90 000 ₽"]
    return []
def scene(g):
    stage=g["stage"]
    if stage==0:
        return ("Перед открытием","Что предложите гостям?",
                "На двери кофейни висит табличка «Скоро открытие». "
                "Кофемашина готова. Выберите главное предложение.")
    if stage==1:
        p=PRODUCTS[g["product"]]
        return ("Первый день","Какую цену укажете?",
                f"Гость ждёт у стойки. Вы готовите «{p['name']}». "
                f"Ингредиенты и упаковка стоят {fmt(g['cogs'])} на чек. "
                "Аренда и зарплата в эту сумму не входят.")
    if stage==2:
        m=g["monthly"][-1]
        return ("Первые результаты","Как привлечёте больше гостей?",
                f"За первый месяц продано {m['orders']} чеков. "
                f"Прибыль после постоянных расходов — {fmt(m['profit'])}. "
                "Рядом работают офисы, а постоянные гости возвращаются за кофе.")
    if stage==3:
        previous=g.get("coffee_choices",[])
        bridge=[
            "После дегустации в офисах о кофейне узнало больше людей.",
            "Клуб постоянных гостей начал приводить новые заказы.",
            "Отдельная выдача помогает обслуживать гостей быстрее.",
            "Вы сохранили привычный режим работы.",
        ][previous[2]] if len(previous)>2 else "Кофейня работает в обычном режиме."
        return ("Сбой оборудования","Как поступите?",
                f"{bridge} Сегодня утром холодильник перестал охлаждать. "
                "Продукты придётся переместить в исправный холодильник или списать.")
    if stage==4:
        previous=g.get("coffee_choices",[])
        after=("После вынужденного выходного кофейня снова открылась."
               if len(previous)>3 and previous[3]==2 else
               "Холодильник снова работает.")
        return ("Запрос от клиента","Что ответите?",
                f"{after} Менеджер соседнего офиса пишет: "
                "«Сможете подготовить 10 кофе к 9:00? Хотим забирать заказы без очереди по пятницам».")
    if stage==5:
        previous=g.get("coffee_choices",[])
        option=previous[4] if len(previous)>4 else 0
        customer_note=[
            "Соседний офис оформляет заказы заранее.",
            "Теперь вы доставляете кофе в соседний офис.",
            "Первый офисный заказ вы собрали вручную.",
            "Офис выбрал другую кофейню.",
        ][option]
        last=g["monthly"][-1]
        return ("Следующий месяц","Как будете привлекать гостей?",
                f"{customer_note} В прошлом месяце продано {last['orders']} чеков. "
                "Рядом есть жилые дома и офисы. Выберите способ продвижения.")
    raise ValueError("game finished")
def record(g,label,consequence,learning,dimension,risky=False):
    g["history"].append({"stage":g["stage"]+1,"choice":label,"consequence":consequence,
                         "learning":learning,"dimension":dimension,"trait":"impulse" if risky else "care",
                         "risky":risky,"topic":dimension,"immediate_cost":0})
    g["last_explanation"]=consequence

def debit_capex(g,items):
    amount=sum(v for _,v in items)
    g["cash"]-=amount
    g["investments"]+=amount
    g["coffee_capex"]+=amount

def operating_month(g):
    month=len(g["monthly"])+1
    if month>5: raise ValueError("too many months")
    p=PRODUCTS[g["product"]]
    # Explicit deterministic assumptions. No random noise or unexplained percentage multipliers.
    base=p["base"]
    price_ratio=g["price"]/p["price"]
    # Price sensitivity differs for each offer in the revised case.
    sensitivity = (1.35, 1.65, .95)[g["product"]] if g.get("editorial_pricing") else .6
    price_factor=max(.55,1-(price_ratio-1)*sensitivity)
    trust_factor=max(.65,1+(g["trust"]-56)/300)
    demand=max(0,round(base*price_factor*trust_factor*g["coffee_demand_multiplier"]*g["coffee_loyalty_multiplier"])+g.get("coffee_growth_daily",0)*24+g.get("coffee_customer_monthly_orders",0)+g["coffee_extra_orders"])
    capacity=g["capacity"]
    orders=min(demand,capacity)
    revenue=orders*g["price"]
    variable=orders*g["cogs"]
    recurring_promo = ([("Бонусные чашки по программе лояльности",g["coffee_loyalty_monthly_cost"])]
                       if g["coffee_loyalty_monthly_cost"] else []) + ([("Клуб постоянных гостей (24 дня)",g["coffee_growth_monthly_cost"])] if g.get("coffee_growth_monthly_cost") else [])
    period_costs=list(g["coffee_month_costs"])+recurring_promo
    extra=sum(v for _,v in period_costs)
    fixed=g["fixed"]
    profit=revenue-variable-fixed-extra
    cash_before=g["cash"]
    g["cash"]+=profit
    row={"month":month,"demand":demand,"orders":orders,"lost":max(0,demand-orders),
         "price":g["price"],"cogs_per":g["cogs"],"revenue":revenue,"variable":variable,
         "fixed":fixed,"marketing":extra,"other_expenses":0,"profit":profit,
         "cash_end":g["cash"],"cash_before":cash_before,"trust_end":g["trust"],
         "unit_margin":g["price"]-g["cogs"],"contribution":revenue-variable,"capacity":capacity,
         "cost_items":period_costs,"fixed_items":list(g["coffee_running_costs"]),
         "demand_baseline":base,"demand_price_factor":price_factor,
         "demand_trust_factor":trust_factor,"demand_extra":g["coffee_extra_orders"]+g.get("coffee_growth_daily",0)*24+g.get("coffee_customer_monthly_orders",0),
         "demand_multiplier":g["coffee_demand_multiplier"]*g["coffee_loyalty_multiplier"]}
    g["monthly"].append(row)
    g["coffee_month_costs"]=[]
    g["coffee_extra_orders"]=0
    g["coffee_demand_multiplier"]=1.0
    if row["lost"]>0: g["trust"]=max(15,g["trust"]-4)
    elif row["orders"]>0: g["trust"]=min(95,g["trust"]+1)
    return row

def apply(g,index):
    step=g["stage"]
    labels=options(g)
    if not 0<=index<len(labels):raise IndexError("invalid option")
    label=labels[index]
    g["coffee_last_choice"]=index
    if step==0:
        p=PRODUCTS[index]
        g["product"]=index
        g["coffee_current_product"]=p["name"]
        g["price"]=p["price"]; g["cogs"]=sum(v for _,v in p["costs"])
        g["coffee_costs"]=list(p["costs"])
        g["coffee_setup"]=list(p["setup"])
        debit_capex(g,p["setup"])
        record(g,label,
            f"Для продукта «{p['name']}» куплено оборудование:\n{item_lines(p['setup'])}\n"
            f"Итого {fmt(sum(v for _,v in p['setup']))}. На счёте осталось {fmt(g['cash'])}. "
            "Оборудование — вложение в бизнес, поэтому эта сумма не повторится в ежемесячных расходах.",
            "Вложения в оборудование уменьшают деньги на счёте, а ингредиенты учитываются только при продаже.",
            "strategy")
    elif step==1:
        p=PRODUCTS[g["product"]]
        price=[round(p["price"]*.9/10)*10,p["price"],round(p["price"]*1.17/10)*10,
               round(p["price"]*.8/10)*10][index]
        g["price"]=price
        risky=price<g["cogs"]
        record(g,label,
            f"Цена за чек — {fmt(price)}. Продукты и упаковка — {fmt(g['cogs'])}. "
            f"Разница с одного чека до оплаты аренды и зарплаты — {fmt(price-g['cogs'])}. "
            + ("Себестоимость оказалась выше цены. Каждый такой чек уменьшает результат бизнеса." if risky else
               "Из этой суммы вы оплачиваете постоянные расходы."),
            "Не путайте выручку и прибыль: из маржи нужно оплатить аренду, сотрудников и другие постоянные расходы.",
            "finance",risky)
        operating_month(g)
    elif step==2:
        if index==0:
            g["coffee_extra_orders"]+=90
            g["coffee_month_costs"].append(("Пробники и доставка в офисы",12000))
            g["trust"]+=3
            explanation="Провели дегустацию у соседних офисов за 12 000 ₽. По условиям игры это ещё 90 потенциальных заказов в этом месяце."
        elif index==1:
            g["coffee_growth_daily"]=10
            g["coffee_growth_monthly_cost"]=9000
            g["trust"]+=3
            explanation="Запустили клуб постоянных гостей за 9 000 ₽ в месяц. По условиям игры он привлекает ещё 10 потенциальных заказов в день — 240 за 24 рабочих дня."
        elif index==2:
            debit_capex(g,[("Стойка отдельной выдачи",10000)])
            g["capacity"]+=120
            g["coffee_extra_orders"]+=35
            g["trust"]+=4
            explanation="Установили стойку выдачи за 10 000 ₽. Теперь можно обслужить на 120 чеков в месяц больше. По условиям игры это ещё 35 потенциальных заказов."
        else:
            explanation="Вы оставили текущий режим работы. Дополнительных расходов нет, спрос остаётся прежним."
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,explanation,
               "Спрос и фактические продажи различаются: дополнительные гости приносят деньги, если вы успеваете их обслуживать.",
               "growth",False)
        operating_month(g)
    elif step==3:
        if index==0:
            expense=[("Аренда холодильника на три дня",12000),("Срочный ремонт",15000)]
            g["trust"]+=5
            note="На время ремонта арендовали холодильник. Кофейня открылась вовремя."
        elif index==1:
            expense=[("Новый холодильник",75000)]
            g["trust"]+=2
            note="Купили новый холодильник. Кофейня открылась вовремя, а деньги на оборудование списаны один раз."
        else:
            expense=[("Списанные продукты",18000)]
            g["trust"]-=5
            g["coffee_demand_multiplier"]*=.96  # one day closed in a 24-day working month
            note="Закрыли кофейню на день и списали продукты. За месяц получилось меньше продаж."
        if index==1:
            debit_capex(g,expense)
        else:
            crisis_cost=sum(v for _,v in expense)
            g["cash"]-=crisis_cost
            g["crisis_expense"]+=crisis_cost
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,f"{note}\n{item_lines(expense)}\nИтого {fmt(sum(v for _,v in expense))}.",
               "Разовые потери и вложения в оборудование учитываются отдельно от обычных расходов.",
               "resilience",index==2)
        operating_month(g)
    elif step==4:
        if index==0:
            debit_capex(g,[("Настройка предзаказов для офисов",25000)])
            g["fixed"]+=2000
            g["coffee_running_costs"].append(("Сервис предзаказа",2000))
            g["capacity"]+=120
            g["coffee_customer_monthly_orders"]+=75
            g["trust"]+=6
            note=("«Подключим предзаказ». Настройка стоила 25 000 ₽, "
                  "сервис — 2 000 ₽ в месяц. По условиям игры это ещё 75 потенциальных заказов в месяц "
                  "и +120 чеков пропускной способности.")
        elif index==1:
            g["fixed"]+=8000
            g["coffee_running_costs"].append(("Доставка в соседний офис",8000))
            g["capacity"]+=80
            g["coffee_customer_monthly_orders"]+=95
            g["trust"]+=5
            note=("«Организуем доставку в офис». Доставка стоит 8 000 ₽ в месяц, "
                  "мощность +80 чеков; модель предполагает +95 заказов в месяц.")
        elif index==2:
            g["coffee_month_costs"].append(("Доплата за раннюю сборку офисного заказа",4000))
            g["coffee_extra_orders"]+=20
            g["trust"]+=3
            note=("«Подготовлю заказ к 9:00». Ранняя подготовка стоила 4 000 ₽ "
                  "и выполнили дополнительные офисные заказы без отдельной системы.")
        else:
            g["coffee_customer_monthly_orders"]-=35
            g["trust"]-=9
            note=("«Пока не принимаем заказы для офисов». Менеджер выбрал другую кофейню. "
                  "По учебной модели потенциальный спрос снизился на 35 заказов в месяц.")
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,note,
               "Ответ клиенту меняет доверие и спрос; расходы на сервис и доставку учитываются отдельно.",
               "customers",index==3)
        operating_month(g)

    elif step==5:
        campaigns=[
            ([("Реклама в районе: 500 переходов по 60 ₽",30000)],60,
             "По условиям игры: из 500 переходов 12% закончились покупкой — 60 дополнительных заказов."),
            ([("Плакаты и купоны в соседних офисах",15000)],35,
             "Учебное допущение: партнёрство с офисами принесло 35 дополнительных заказов."),
            ([("СМС-рассылка прежним гостям",4000),("Погашение купонов",4000)],25,
             "Учебное допущение: СМС и купоны вернули 25 гостей."),
            ([],0,"Вы не потратили деньги на привлечение, спрос остался базовым."),
            ([("Широкая рекламная кампания",90000)],90,
             "Учебное допущение: широкая кампания принесла 90 дополнительных заказов, но стоила 90 000 ₽."),
        ]
        if g.get("editorial_flow"):
            district, offices, guests = EDITORIAL_CAMPAIGN_COSTS
            campaigns = [
                ([("Реклама в районе: 300 переходов по 40 ₽", district)], 60,
                 "Рекламу увидели жители района. Из 300 переходов модель учитывает 60 потенциальных заказов."),
                ([("Купоны в соседних офисах", offices)], 35,
                 "Купоны в соседних офисах добавили 35 потенциальных заказов."),
                ([("СМС и купоны для прежних гостей", guests)], 25,
                 "Рассылка добавила 25 потенциальных заказов от прежних гостей."),
                campaigns[3],
            ]
        costs,extra,note=campaigns[index]
        g["coffee_month_costs"].extend(costs)
        g["coffee_extra_orders"]=extra
        record(g,label,note+("\n"+item_lines(costs) if costs else ""),
               "Сравните дополнительные заказы с расходами и маржинальным доходом с одного чека.",
               "growth",index==4)
        operating_month(g)
    else: raise ValueError("game finished")
    g.setdefault("coffee_choices",[]).append(index)
    g["stage"]+=1
    g["finished"]=g["stage"]==6

def story_feedback(g):
    step=g["stage"]-1
    note=g["history"][-1]["consequence"].split("\n")[0]
    if step==0:
        return (f"<b>Меню готово</b>\n\nВы выбрали «{PRODUCTS[g['product']]['name']}». "
                f"Оборудование для запуска стоило {fmt(g['investments'])}.\n"
                f"На счёте: {fmt(g['cash'])}")
    m=g["monthly"][-1]
    previous=g["monthly"][-2] if len(g["monthly"])>1 else None
    contribution=m["revenue"]-m["variable"]
    if step==1:
        details=(f"Продано {m['orders']} чеков.\n"
                 f"({fmt(m['price'])} − {fmt(m['cogs_per'])}) × {m['orders']} = "
                 f"{fmt(contribution)} после затрат на продукты и упаковку.\n"
                 f"После аренды, зарплат и других расходов ({fmt(m['fixed'])}) "
                 f"прибыль составила <b>{fmt(m['profit'])}</b>.")
    else:
        change_orders=m["orders"]-previous["orders"]
        change_profit=m["profit"]-previous["profit"]
        orders_note=(f"на {change_orders} больше, чем месяц назад" if change_orders>0 else
                     f"на {abs(change_orders)} меньше, чем месяц назад" if change_orders<0 else "столько же, сколько месяц назад")
        profit_note=(f"выросла на {fmt(change_profit)}" if change_profit>0 else
                     f"снизилась на {fmt(abs(change_profit))}" if change_profit<0 else
                     "не изменилась")
        details=(f"Продажи: {m['orders']} чеков ({orders_note}).\n"
                 f"Прибыль: <b>{fmt(m['profit'])}</b> ({profit_note}).")
        if step==2 and g.get("coffee_growth_daily"):
            details=("Клуб постоянных гостей: 10 дополнительных потенциальных заказов в день, "
                     "240 за месяц. Фактические продажи зависят от загрузки кофейни.\n"
                     +details)
    return (f"<b>Что изменилось</b>\n\n{note}\n\n"
            f"{details}\nНа счёте: {fmt(g['cash'])}.\n"
            "<i>Все расходы — /stats</i>")
def stats(g):
    """Optional, detailed ledger. Keep it out of the story chat."""
    product=PRODUCTS[g["product"]] if g["product"]>=0 else None
    if not g["monthly"]:
        lines=["<b>Экономика кофейни</b>",
               f"На счёте: {fmt(g['cash'])}"]
        if product is not None:
            lines.extend([
                "",
                "<b>Оборудование для старта</b>",
                item_lines(g["coffee_setup"]),
                f"Всего: {fmt(g['investments'])}",
                "",
                "<b>Себестоимость одного чека</b>",
                item_lines(g["coffee_costs"]),
                f"Всего: {fmt(g['cogs'])}",
                "",
                "<b>Ежемесячные расходы</b>",
                item_lines(FIXED),
                f"Всего: {fmt(sum(x for _,x in FIXED))}",
            ])
        lines.append("\n<i>Это учебная модель. После установки цены появится отчёт о продажах.</i>")
        return "\n".join(lines)
    m=g["monthly"][-1]
    lines=[
        f"<b>Экономика кофейни за месяц {m['month']}</b>",
        f"Продажи: {m['orders']} чеков из {m['demand']} возможных.",
        f"Выручка: {m['orders']} × {fmt(m['price'])} = {fmt(m['revenue'])}",
        "",
        "<b>Себестоимость одного чека</b>",
        item_lines(g["coffee_costs"]),
        f"Всего за {m['orders']} чеков: −{fmt(m['variable'])}",
        f"<b>Маржинальный доход: {m['orders']} × ({fmt(m['price'])} − {fmt(m['cogs_per'])}) = {fmt(m['revenue']-m['variable'])}</b>",
        "",
        "<b>Постоянные расходы</b>",
        item_lines(m["fixed_items"]),
        f"Всего: −{fmt(m['fixed'])}",
    ]
    if m["cost_items"]:
        lines.extend(["","<b>Акции и продвижение</b>",item_lines(m["cost_items"])])
    lines.extend([
        "",
        f"Расчёт прибыли: {fmt(m['revenue']-m['variable'])} − {fmt(m['fixed'])} − {fmt(m['marketing'])} = {fmt(m['profit'])}",
        f"<b>Прибыль месяца: {fmt(m['profit'])}</b>",
        f"На счёте: {fmt(g['cash'])}",
        "",
        f"Разовые вложения в оборудование за игру: {fmt(g['investments'])}",
        f"Разовые потери от кризиса: {fmt(g['crisis_expense'])}",
        "",
        "<i>Спрос — учебное допущение: базовый поток, цена, доверие и выбранные действия. "
        "Это не реальные рыночные данные.</i>",
    ])
    return "\n".join(lines)


def reconcile(g):
    profits=sum(m["profit"] for m in g["monthly"])
    expected=g["capital"]-g["investments"]+profits-g["crisis_expense"]
    assert abs(expected-g["cash"])<.01,(expected,g["cash"])
    assert len(g["history"])==g["stage"]
    assert all(m["profit"]==m["revenue"]-m["variable"]-m["fixed"]-m["marketing"] for m in g["monthly"])
    assert all(m["fixed"]==sum(v for _,v in m["fixed_items"]) for m in g["monthly"])
    return True
