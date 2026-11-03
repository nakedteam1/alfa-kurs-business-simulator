"""Transparent, educational coffee shop financial model.

All amounts are illustrative RUB assumptions for a small takeaway coffee shop.
No claim is made that the amounts represent actual market prices.
Expenses are booked once and cash reconciles with operating result and capex.
"""
PRODUCTS = [
    {"name":"Кофе с собой", "price":260,"costs":[("Кофейные зёрна",31),("Молоко и сахар",36),("Стакан и крышка",17)],
     "setup":[("Кофемолка и допоборудование",45000),("Вывеска и меню",15000)],"base":720},
    {"name":"Кофе + завтрак", "price":390,"costs":[("Кофе и молоко",45),("Ингредиенты завтрака",85),("Упаковка и расходники",20)],
     "setup":[("Гриль для завтраков",45000),("Холодильник и хранение",25000),("Посуда и инвентарь",15000)],"base":620},
    {"name":"Авторские напитки", "price":490,"costs":[("Кофе, сиропы, фрукты",125),("Молоко и топпинги",60),("Стакан и расходники",25)],
     "setup":[("Профессиональный блендер",65000),("Холодильная витрина",35000),("Инвентарь бариста",10000)],"base":470},
]
FIXED = [("Аренда точки",55000),("Зарплата бариста",72000),("Коммунальные услуги",12000),("Касса, связь и учёт",6000)]
INITIAL_CASH = 650000
MONTH_CAPACITY = 760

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
              "coffee_cash_open":INITIAL_CASH,"coffee_month1_checked":False,"coffee_loyalty_multiplier":1.0,"coffee_loyalty_monthly_cost":0,
              "coffee_month_risks":[],"monthly":[],"history":[],"stage":0,"finished":False,
              "trust":56,"price":0,"cogs":0,"product":-1,"debt":0,
              "investments":0,"crisis_expense":0})

def snapshot(g):
    return {"cash":g["cash"],"profit":sum(m["profit"] for m in g["monthly"]),
            "capex":g["investments"],"trust":g["trust"],"orders":sum(m["orders"] for m in g["monthly"])}

def options(g):
    s=g["stage"]
    if s==0: return [p["name"] for p in PRODUCTS]
    if s==1:
        base=PRODUCTS[g["product"]]["price"]
        prices=[round(base*.9/10)*10,base,round(base*1.17/10)*10,max(10,int(g["cogs"]*.83))]
        return [f"Назначить цену {fmt(price)}" for price in prices]
    if s==2:
        return ["Оплатить утренние смены помощника", "Ввести шестой кофе в подарок",
                "Раздать купоны новым гостям", "Не менять работу с жалобами"]
    if s==3:
        return ["Арендовать холодильник и вызвать мастера",
                "Купить новый холодильник", "Продолжить работу без холодильника"]
    if s==4:
        return ["Нанять второго бариста", "Внедрить предзаказ за 25 000 ₽",
                "Сократить часы работы", "Убрать бариста из смены"]
    if s==5:
        return ["Запустить рекламу на 30 000 ₽", "Договориться с соседними офисами за 15 000 ₽",
                "Отправить купоны гостям за 8 000 ₽", "Оставить всё как есть",
                "Потратить 90 000 ₽ на широкую рекламу"]
    return []

def scene(g):
    step=g["stage"]
    if step==0:
        return ("Запуск кофейни","С какого продукта начнёте?",
            "Вы управляете маленькой кофейней навынос. Оборудование для приготовления кофе уже есть. "
            f"На счёте {fmt(g['cash'])}. Это условный учебный бюджет.\n\n"
            "Каждое предложение требует отдельного оборудования: после выбора покажем точный состав вложений. "
            "Сначала выберите основной продукт.")
    if step==1:
        p=PRODUCTS[g["product"]]
        return ("Цена и первый месяц","Какую цену назначите за один чек?",
            f"Вы выбрали «{p['name']}» и приобрели оборудование на {fmt(sum(x for _,x in p['setup']))}:\n"
            f"{item_lines(p['setup'])}\n\n"
            f"Себестоимость одного чека — {fmt(g['cogs'])}:\n{item_lines(p['costs'])}\n\n"
            "Эти ингредиенты оплачиваются при каждой продаже. Отдельно ежемесячно вы платите:\n"
            f"{item_lines(FIXED)}\n\n"
            f"Если продать {p['base']} чеков в месяц по {fmt(p['price'])}, выручка составит {fmt(p['base']*p['price'])}. "
            "Это ориентир для выбора цены, а не гарантированный спрос.")
    if step==2:
        m=g["monthly"][-1]
        return ("Отзывы гостей","Что сделаете с утренней очередью?",
            f"За первый месяц кофейня продала {m['orders']} чеков. "
            "Гость написал: «Кофе вкусный, но утром я дважды ушёл из-за очереди».\n\n"
            "Бариста не всегда успевает обслуживать гостей до работы. "
            "Решите, как поступить с этой ситуацией.")
    if step==3:
        return ("Непредвиденная ситуация","Как поступите с поломкой?",
            "Утром перестал работать холодильник. Молоко и продукты для завтраков нельзя хранить без охлаждения. "
            "Открытие кофейни уже через час. Как поступите?")
    if step==4:
        m=g["monthly"][-1]
        return ("Работа команды","Как справитесь с нагрузкой на точку?",
            f"В прошлом месяце вы обслужили {m['orders']} гостей, ещё {m['lost']} не дождались заказа. "
            "В часы пик один бариста и владелец точки не успевают готовить всё вовремя. "
            f"На счёте {fmt(g['cash'])}. Выберите действие на следующий месяц.")
    if step==5:
        m=g["monthly"][-1]
        return ("Последний месяц","Как привлечёте гостей в заключительном месяце?",
            f"На счёте {fmt(g['cash'])}. За прошлый месяц прибыль составила {fmt(m['profit'])}. "
            "Можно потратить деньги на конкретный канал привлечения или оставить бюджет без изменений. "
            "У каждого канала есть учебная оценка числа дополнительных заказов, которую покажем после решения.")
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
    demand=max(0,round(base*price_factor*trust_factor*g["coffee_demand_multiplier"]*g["coffee_loyalty_multiplier"])+g["coffee_extra_orders"])
    capacity=g["capacity"]
    orders=min(demand,capacity)
    revenue=orders*g["price"]
    variable=orders*g["cogs"]
    recurring_promo = ([("Бонусные чашки по программе лояльности",g["coffee_loyalty_monthly_cost"])]
                       if g["coffee_loyalty_monthly_cost"] else [])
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
         "unit_margin":g["price"]-g["cogs"],"capacity":capacity,
         "cost_items":period_costs,"fixed_items":list(g["coffee_running_costs"]),
         "demand_baseline":base,"demand_price_factor":price_factor,
         "demand_trust_factor":trust_factor,"demand_extra":g["coffee_extra_orders"],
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
               max(10,int(g["cogs"]*.83))][index]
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
            g["fixed"]+=18000;g["capacity"]+=110
            g["coffee_running_costs"].append(("Помощник в утренние смены",18000))
            g["trust"]+=7
            explanation="Помощник стоит 18 000 ₽ в месяц: 12 смен по 1 500 ₽. Очередь стала короче, пропускная способность выросла на 110 чеков."
        elif index==1:
            g["coffee_loyalty_multiplier"]=1.10
            g["coffee_loyalty_monthly_cost"]=9000
            explanation="В учебной модели программа «шестой кофе бесплатно» повышает повторный спрос на 10%. Бонусы обходятся в 9 000 ₽ в месяц."
        elif index==2:
            g["coffee_extra_orders"]=45
            g["coffee_month_costs"].append(("Купоны на первую покупку",10000))
            explanation="Выделено 10 000 ₽ на погашение купонов. Предполагаем, что акция привела 45 дополнительных гостей."
        else:
            g["trust"]-=9
            explanation="На жалобы не ответили. Прямых расходов нет, но доверие падает, и возвращается меньше гостей."
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,explanation,
               "Прямые расходы, изменение спроса и доверия указаны отдельно — это допущения учебной модели.",
               "customers",index==3)
        operating_month(g)
    elif step==3:
        if index==0:
            expense=[("Аренда холодильника на три дня",12000),("Срочный ремонт",15000)]
            g["trust"]+=5
            note="Арендовали резервный холодильник и отремонтировали основной. Работа почти не прерывалась."
        elif index==1:
            expense=[("Новый холодильник",75000)]
            g["trust"]+=2
            note="Новый холодильник установлен. Это вложение в оборудование, а не ежедневные расходы."
        else:
            expense=[("Списание испорченных продуктов",18000),("Возвраты и компенсации гостям",42000)]
            g["trust"]-=15
            note="Работа без исправного холодильника привела к списаниям и возвратам."
        if index==1:
            debit_capex(g,expense)
            crisis_cost=0
        else:
            crisis_cost=sum(v for _,v in expense)
            g["cash"]-=crisis_cost
            g["crisis_expense"]+=crisis_cost
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label, f"{note}\n{item_lines(expense)}\nИтого {fmt(sum(v for _,v in expense))}.",
               "Разовые потери и покупка оборудования отражаются отдельно от обычных ежемесячных расходов.",
               "resilience",index==2)
        operating_month(g)
    elif step==4:
        if index==0:
            g["fixed"]+=38000;g["capacity"]+=170
            g["coffee_running_costs"].append(("Второй бариста",38000))
            note="Второй бариста обходится в 38 000 ₽ в месяц. Теперь можно обслужить на 170 гостей больше."
        elif index==1:
            debit_capex(g,[("Настройка системы предзаказа",25000)])
            g["capacity"]+=120;g["fixed"]+=2000
            g["coffee_running_costs"].append(("Сервис предзаказа",2000))
            note="Система предзаказа стоила 25 000 ₽ на запуск и ещё 2 000 ₽ в месяц. Очередь сократилась, мощность выросла на 120 заказов."
        elif index==2:
            g["fixed"]-=12000;g["capacity"]-=100
            g["coffee_running_costs"].append(("Экономия от сокращения часов", -12000))
            note="Сокращён график: экономия на сменах и коммунальных услугах 12 000 ₽ в месяц, но можно обслужить на 100 гостей меньше."
        else:
            g["fixed"]-=36000;g["capacity"]-=220;g["trust"]-=8
            g["coffee_running_costs"].append(("Экономия на сотруднике", -36000))
            note="Сэкономили 36 000 ₽ в месяц, но число обслуживаемых гостей уменьшилось на 220. Очереди выросли."
        g["capacity"]=max(120,g["capacity"]);g["trust"]=max(15,g["trust"])
        record(g,label,note,"Изменение нагрузки влияет на число выполненных заказов, а зарплата — на ежемесячные расходы.",
               "team",index==3)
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
    g["stage"]+=1
    g["finished"]=g["stage"]==6

def stats(g):
    if not g["monthly"]:
        return ("☕ <b>Учебная экономика кофейни</b>\n"
                f"На счёте {fmt(g['cash'])}.\nОборудование: {fmt(g['investments'])}.\n"
                "После выбора цены появится отчёт о продажах.")
    m=g["monthly"][-1]
    lines=[
        "☕ <b>Отчёт кофейни: месяц "+str(m["month"])+"</b>",
        f"Спрос по модели: {m['demand']} чеков. Обслужено: {m['orders']}. Не обслужено: {m['lost']}.",
        f"Выручка: {m['orders']} × {fmt(m['price'])} = {fmt(m['revenue'])}",
        f"Ингредиенты и упаковка: {m['orders']} × {fmt(m['cogs_per'])} = −{fmt(m['variable'])}",
        "Постоянные расходы:",
        item_lines(m["fixed_items"]),
        f"Всего постоянные расходы: −{fmt(m['fixed'])}",
    ]
    if m["cost_items"]:
        lines.extend(["Расходы на акции и продвижение:",item_lines(m["cost_items"])])
    lines.extend([
        f"Прибыль за месяц: {fmt(m['profit'])}",
        f"На счёте после месяца: {fmt(m['cash_end'])}",
        f"Оборудование за всю игру: {fmt(g['investments'])} (вычтено из счёта, отдельно от прибыли)",
        f"Разовые убытки от кризиса: {fmt(g['crisis_expense'])}",
        "Предполагаемый спрос: базовый поток × поправка на цену × доверие + эффект выбранных действий.",
        f"Базовый поток: {m['demand_baseline']} чеков; поправка цены: {m['demand_price_factor']:.2f}; "
        f"доверия: {m['demand_trust_factor']:.2f}. Дополнительные заказы: {m['demand_extra']}.",
        "<i>Все суммы и коэффициенты — учебные допущения, не рыночная статистика.</i>",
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
