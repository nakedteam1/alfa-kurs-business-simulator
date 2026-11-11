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

def options(g):
    stage=g["stage"]
    if stage==0:
        return [p["name"] for p in PRODUCTS]
    if stage==1:
        p=PRODUCTS[g["product"]]
        prices=[round(p["price"]*.9/10)*10,p["price"],
                round(p["price"]*1.17/10)*10,round(p["price"]*.8/10)*10]
        return [f"Написать на ценнике {fmt(x)}" for x in prices]
    if stage==2:
        return ["Раздать пробники в офисах · 12 000 ₽",
                "Запустить клуб постоянных гостей · 9 000 ₽/мес.",
                "Сделать отдельную выдачу · 10 000 ₽",
                "Пока расти без вложений"]
    if stage==3:
        return ["Взять холодильник напрокат и вызвать мастера",
                "Купить новый холодильник",
                "Закрыться на день"]
    if stage==4:
        return ["«Да, подключим предзаказ»",
                "«Согласуем регулярную доставку»",
                "«Соберу вручную к 9:00»",
                "«Нет, нам не до ваших заказов»"]
    if stage==5:
        return ["Реклама поблизости · 30 000 ₽",
                "Купоны в соседних офисах · 15 000 ₽",
                "SMS прежним гостям · 8 000 ₽",
                "Сохранить текущий поток",
                "Реклама по всему городу · 90 000 ₽"]
    return []
def scene(g):
    stage=g["stage"]
    if stage==0:
        return ("Скоро открытие","Что будет главным в меню?",
                "☕ Кофемашина уже стоит у окна. Осталось выбрать, за чем гости будут возвращаться.")
    if stage==1:
        p=PRODUCTS[g["product"]]
        return ("Утро открытия","Какую цену укажете?",
                f"Первый гость ждёт у стойки. «{p['name']}» обходится в {fmt(g['cogs'])} за чек — "
                "это ингредиенты и упаковка, без аренды и зарплат.")
    if stage==2:
        m=g["monthly"][-1]
        result="плюс" if m["profit"]>=0 else "минус"
        return ("Первый месяц позади","Как привлечёте больше гостей?",
                f"Вы продали {m['orders']} чеков; результат месяца — {result} {fmt(abs(m['profit']))}. "
                "Рядом офисы, жильцы и постоянные гости: точку можно развивать.")
    if stage==3:
        prior=g.get("coffee_choices",[])
        bridge=[
            "После пробников о вас узнали в соседних офисах.",
            "Программа постоянных гостей начала приводить новых посетителей.",
            "Выделенная выдача помогает справляться с заказами.",
            "Вы пока сохраняете привычный поток.",
        ][prior[2]] if len(prior)>2 else "Кофейня набирает обороты."
        return ("07:10. Неожиданный сбой","Как сохраните работу?",
                f"{bridge} Но сегодня утром холодильник перестал охлаждать. "
                "Продукты нужно срочно переместить в исправное оборудование или списать.")
    if stage==4:
        prev=g.get("coffee_choices",[])
        crisis=("После вынужденного выходного кофейня открылась снова."
                if len(prev)>3 and prev[3]==2 else
                "Холодильник снова работает, гости возвращаются.")
        return ("Сообщение от гостя","Что Вы ответите?",
                f"{crisis} Менеджер соседнего офиса пишет: «Соберёте 10 кофе к 9:00? "
                "Хотим забирать без очереди каждую пятницу».")
    if stage==5:
        team=g.get("coffee_choices",[])
        last=team[4] if len(team)>4 else 0
        setup=[
            "В офисе рядом теперь оформляют предзаказы.",
            "С соседним офисом согласована регулярная доставка.",
            "Первый офисный заказ вы собрали лично.",
            "Вы решили пока не принимать корпоративные заказы.",
        ][last]
        m=g["monthly"][-1]
        return ("Пятый месяц впереди","Как ускорите развитие?",
                f"{setup} В прошлом месяце продано {m['orders']} чеков. "
                "Рядом есть офисы и активное местное сообщество — можно найти новых гостей.")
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
    # Every 10% higher price is modelled as 6% fewer potential orders.
    price_factor=max(.55,1-(price_ratio-1)*.6)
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
            f"Цена одного чека — {fmt(price)}. Продукты и упаковка — {fmt(g['cogs'])}. "
            f"Разница с одного чека до оплаты аренды и зарплаты — {fmt(price-g['cogs'])}. "
            + ("Каждый чек теперь приносит отрицательную маржу." if risky else
               "Этих денег ещё должно хватить на постоянные расходы."),
            "Не путайте выручку и прибыль: из маржи нужно оплатить аренду, сотрудников и другие постоянные расходы.",
            "finance",risky)
        operating_month(g)
    elif step==2:
        if index==0:
            g["coffee_extra_orders"]+=90
            g["coffee_month_costs"].append(("Пробники и доставка в офисы",12000))
            g["trust"]+=3
            explanation="Раздали пробники в соседних офисах за 12 000 ₽. В учебной модели это +90 потенциальных заказов в этом месяце."
        elif index==1:
            g["coffee_growth_daily"]=10
            g["coffee_growth_monthly_cost"]=9000
            g["trust"]+=3
            explanation="Запустили клуб постоянных гостей за 9 000 ₽ в месяц. Учебное допущение: +10 потенциальных заказов в день, или +240 в месяц (24 рабочих дня)."
        elif index==2:
            debit_capex(g,[("Стойка отдельной выдачи",10000)])
            g["capacity"]+=120
            g["coffee_extra_orders"]+=35
            g["trust"]+=4
            explanation="Поставили стойку за 10 000 ₽. Мощность +120 чеков в месяц; предполагаемый спрос вырос на 35 заказов."
        else:
            explanation="Вы пока ничего не меняете. Сохранили деньги на счёте и прежний поток гостей."
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,explanation,
               "Спрос и фактические продажи различаются: дополнительные гости приносят деньги, если вы успеваете их обслуживать.",
               "growth",False)
        operating_month(g)
    elif step==3:
        if index==0:
            expense=[("Аренда холодильника на три дня",12000),("Срочный ремонт",15000)]
            g["trust"]+=5
            note="Холодильник заменили на время ремонта. Кофейня открылась вовремя."
        elif index==1:
            expense=[("Новый холодильник",75000)]
            g["trust"]+=2
            note="Купили новый холодильник и сохранили рабочий день. Это покупка оборудования."
        else:
            expense=[("Списанные продукты",18000)]
            g["trust"]-=5
            g["coffee_demand_multiplier"]*=.96  # one day closed in a 24-day working month
            note="Кофейня закрылась на день. Продукты пришлось списать, а продажи за месяц снизились примерно на один рабочий день."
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
            note=("«Да, подключим предзаказ». Настройка стоила 25 000 ₽, "
                  "сервис — 2 000 ₽/мес. Учебная модель: +75 потенциальных заказов в месяц "
                  "и +120 чеков пропускной способности.")
        elif index==1:
            g["fixed"]+=8000
            g["coffee_running_costs"].append(("Доставка в соседний офис",8000))
            g["capacity"]+=80
            g["coffee_customer_monthly_orders"]+=95
            g["trust"]+=5
            note=("«Согласуем регулярную доставку». Организация доставки — 8 000 ₽/мес., "
                  "мощность +80 чеков; модель предполагает +95 заказов в месяц.")
        elif index==2:
            g["coffee_month_costs"].append(("Доплата за раннюю сборку офисного заказа",4000))
            g["coffee_extra_orders"]+=20
            g["trust"]+=3
            note=("«Соберу вручную к 9:00». На раннюю подготовку потратили 4 000 ₽ "
                  "и выполнили дополнительные офисные заказы без отдельной системы.")
        else:
            g["coffee_customer_monthly_orders"]-=35
            g["trust"]-=9
            note=("«Нет, нам не до ваших заказов». Офис нашёл другую кофейню. "
                  "По учебной модели потенциальный спрос снизился на 35 заказов в месяц.")
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,note,
               "Ответ клиенту меняет доверие и спрос; расходы на сервис и доставку учитываются отдельно.",
               "customers",index==3)
        operating_month(g)

    elif step==5:
        campaigns=[
            ([("Реклама в районе: 500 переходов по 60 ₽",30000)],60,
             "Учебное допущение: из 500 переходов 12% закончились покупкой — 60 дополнительных заказов."),
            ([("Плакаты и купоны в соседних офисах",15000)],35,
             "Учебное допущение: партнёрство с офисами принесло 35 дополнительных заказов."),
            ([("SMS-рассылка прежним гостям",4000),("Погашение купонов",4000)],25,
             "Учебное допущение: SMS и купоны вернули 25 гостей."),
            ([],0,"Вы не потратили деньги на привлечение, спрос остался базовым."),
            ([("Широкая рекламная кампания",90000)],90,
             "Учебное допущение: широкая кампания принесла 90 дополнительных заказов, но стоила 90 000 ₽."),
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
        return (f"☕ <b>Меню готово</b>\n\n{PRODUCTS[g['product']]['name']}. "
                f"Разовые вложения: {fmt(g['investments'])}.\n"
                f"💰 На счёте: {fmt(g['cash'])}")
    m=g["monthly"][-1]
    previous=g["monthly"][-2] if len(g["monthly"])>1 else None
    contribution=m["revenue"]-m["variable"]
    if step==1:
        details=(f"🧮 ({fmt(m['price'])} − {fmt(m['cogs_per'])}) × {m['orders']} = "
                 f"{fmt(contribution)} маржинального дохода.\n"
                 f"После аренды, зарплат и других постоянных расходов ({fmt(m['fixed'])}) "
                 f"прибыль: <b>{fmt(m['profit'])}</b>.")
    else:
        changeOrders=m["orders"]-previous["orders"]
        changeProfit=m["profit"]-previous["profit"]
        sign1="+" if changeOrders>0 else ""
        sign2="+" if changeProfit>0 else ""
        details=(f"📊 Продажи: {m['orders']} чеков ({sign1}{changeOrders} к прошлому месяцу).\n"
                 f"Прибыль: <b>{fmt(m['profit'])}</b> (изменение {sign2}{fmt(changeProfit)}).")
        if step==2 and g.get("coffee_growth_daily"):
            details=(f"📈 Клуб даёт +10 потенциальных заказов в день (+240 в месяц).\n"
                     + details)
    return (f"☕ <b>Что произошло</b>\n\n{note}\n\n"
            f"{details}\n💰 На счёте: {fmt(g['cash'])}.\n"
            "<i>Расшифровка расходов — /stats</i>")
def stats(g):
    """Optional, detailed ledger. Keep it out of the story chat."""
    product=PRODUCTS[g["product"]] if g["product"]>=0 else None
    if not g["monthly"]:
        lines=["☕ <b>Экономика вашей кофейни</b>",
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
        f"☕ <b>Экономика кофейни · месяц {m['month']}</b>",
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
