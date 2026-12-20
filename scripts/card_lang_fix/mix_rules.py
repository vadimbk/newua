"""Words that mix Latin and Cyrillic look-alike letters (reviewed word by word 2026-12-20): Russian or Ukrainian words typed partly in Latin, Latin codes
and brands typed partly in Cyrillic, the Cyrillic letter Ze instead of the digit 3. Words not listed here and not known to the dictionary stay as they are."""
import re
CY = 'А-Яа-яіїєґёІЇЄҐЁ'; LT = 'A-Za-z'
ENT = r'&(?:amp;)*(?:#\d+|\w+);'
WORD = re.compile(ENT + '|[%s%s]+' % (LT, CY))
TO_CY = {2: str.maketrans('aceopxyABCEHKMOPTX', 'асеорхуАВСЕНКМОРТХ'), 3: str.maketrans('aceopxyiABCEHKMOPTXIï', 'асеорхуіАВСЕНКМОРТХІї')}
TO_LT = str.maketrans('асеорхуітнкмАВСЕНКМОРТХІУї', 'aceopxyithkmABCEHKMOPTXIYï')
def pairs(s): return dict(x.split(':') for x in s.split())
# Latin words: every Cyrillic letter in them has a Latin twin
LATIN = set('''HСS YАТО Сr LVМP SRА ТІN СU NEDА Сargo сu Аh GТ Тоrх СrMo WAGО Сat Toуota ОN mАrms ХL рареr miсro FРЕ СD МR HRС Prо KDЕ kdе сd Sаmsung Тorx ТОRХ ІI
Еxcel НСFC Bоsch МхF ОLED ТIG рin Рin РIN mе СCS сcs NА nа gоld ТL INTERTОOL ТORX Сhang сhang EНR хl СapXon сapxon SMР smр Тоrx СrV СRV аh МW СR molуbdenum Уато ХХL АВS
МSa Мsa АntiStick Tуре НS GIZMATIС Hуundai сlear PVС СV SК Мn SТ ОFF YАTO АI SС mА miсroUSB RСА Batterу Sуstem DС yато yа АC AС PН ААA AAА АAА AАА СAT HЕХ HEХ НT HТ HВ МK TСМ OСP
BК CСА СCA ССA ссa PРЕ ТC МE MЕ СE сe TТ ТT HЕ KН CН cн pн РH IІ IIІ ІII ОK PС HН РоE СK хе hе gт eнr kн CО IIІ yaтo уf Уato Tуre ТS'''.split())
# a fixed answer for the rest
FIX = pairs('''OВP:OVP mВ:мВ IВ:IV cTUВus:cTUVus ВEN:EN ВAr:ВАр кВАr:кВАр ВV:В САТII:CATII САТI:CATI Польшаus:plus QCЗ:QC3 Tуpe:Type полиэстерr:полиэстер kОм:кОм kабельный:кабельный
kабельний:кабельний тоrх:torx mАч:мАч mач:мач mАг:мАг AEГ:AEG СAM:SECAM pащита:защита тORIN:TORIN кW:кВт Xapaкtecтики:Характеристики Maксимalaя:Максимальне bи:и bі:і KНц:кГц
Hазмер:Размер конyекторов:коннекторов kВт:кВт kвт:квт kв:кв kГц:кГц гвоздеq:гвоздей tермопаста:термопаста мV:mV нержавіqyої:нержавіючої maкс:макс ленs:линз безопасностb:безопасности
безопасностьs:безопасность осцилографa:осциллографа Сnеплер:Степлер Nм:Нм АААx:AAAx xААА:xAAA протоколівl:протоколів~I aработу:работу Цифrowe:Цифровая напряжениеv:напряжением
пopтaмм:портами иcпoльзуeтьcя:используется изготовлеa:изготовлена нековзrою:нековзкою ГSM:GSM Vміцна:міцна йTFT:й~TFT мCФ:мкФ WINГ:WING AЗ:AC выпopлнeнo:выполнено
Зappy:Зарядний poppy:міцному вибycь:вибере двигуFFнів:двигунів FFклaпaнa:клапана микрофонFF:микрофон доступнFFых:доступных доступнийFFi:доступних автомFFобілі:автомобілі вepactaк:верстак
Clecapний:Слюсарний іeeт:має хRСА:хRCA Iвих:Iвих GОм:ГОм изoлиpoвaнaя:изолированная эфeктивнoй:эффективной диagocтикa:діагностика pemoнт:ремонт кopotoгo:короткого ЗкBт:3кВт фиберглаcса:фибергласса ВАr:ВАр AWГ:AWG MФ:МФ BHAГP:ВНАГР Bзготовлен:Изготовлен''')
# right words that the spelling dictionaries do not hold
KNOWN = set('''мач ач мб бар прикуривателя безмонтажна бессвинцовой шлицевая пневмовзрыв пневмовибух моно піскоструму бокорезы крепежами автомастерских пневмогайковерт колёсикам самодиагностика
экологичная премиум русский шпилек инверторное обжима мом мвыб мвиб скопах впп всреднеквадр всередньоквадр вес термопаста мп спрей пневмогайковерт шиномонтажа накидной обр выколоток ачх дк
хроммолибденовой сервисах инфлятор объёмом микропаяльник динамометричный надёжность противокоррозионными пневмоинструмента пневмогайковерты шиномонтажных пневмогайковерти заламинированными
стайнет сідваєть автокондиціонерів водоразбавляемых відлущень шпильковерт самозажимной ресурс мастила задирів рассухариватель слотовані автокузовних стеклоподъёмника смарттерміналом
инверторного акб инверторный стійкова гіпсоволокна гранному автоекспертів іскр шурупок шиномонтажный моніторувати електрофарбою технороллер отжим електрофарбування гом високоомметр електроносієм
омнідирекціональний пневмощільність вражаючу саморегулююча иммобилайзера спецфункций автоопределение рукой прилегание фм чм амн фмн чмн рвд грс дхшхв'''.split())
GLUE = {'ВР', 'ммХ', 'мкХ', 'хМ', 'мх', 'ммх', 'Врр', 'мВрр', 'Вр', 'ВАС', 'АхГ', 'АхГод', 'Рмакс', 'хРН', 'ВтСЕ', 'ммТСТ', 'ммССА', 'АИзмерение', 'Нх', 'хЗ', 'хЗЗ', 'Зх'}   # a unit or a multiplication sign next to a code
PHRASE = [(re.compile(a), b, l) for a, b, l in (
    (r'\s*:?\s*Додати замітку Редагувати zametk[уy]', '', 3), (r'(?<=\d)H/м', 'Н/м', 0), (r'безопасностb', 'безпеки', 3), (r'SDS Польшаus', 'SDS-plus', 0), (r'(\d) Мs/с', r'\1 MS/s', 0), (r'Höгert', 'Högert', 0), (r'находять под pукoй', 'знаходяться під рукою', 3),
    (r'паяльник cо спунжем', 'паяльник зі спонжем', 3), (r'cpeз(?= */ *90)', 'зріз', 3), (r'щипцов Зoд\.', 'щипцов 3 ед.', 2), (r'1xЗ4-Зі ?[PР]\b', '1x34-3i P', 3), (r'(?<=\d) Вг?V/CAT', ' В/CAT', 0), (r'TЗ(?=\d)', 'T3', 0), (r'Комерційні TЗ', 'Комерційні ТЗ', 3), (r'ДKЗ', 'ДК3', 0), (r'\(І\)(?=.*\([IІ]{2}\))', '(I)', 0),
    (r'(?<![%s])З(?=-м[aа]\b)' % CY, '3', 3))]
THREE = re.compile(r"(?<![%s])(?:З(?=[0-9])|(?<=[0-9])З(?![%s])|(?<=[0-9][.,])З(?![%s]| ?відстан)|(?<=[0-9])З(?=(?:мм|см|кг)\b)|(?<=[0-9][.,])З(?=(?:мм|см|кг|В|-)\b)|З(?=[.,/][0-9З])|З(?=(?:мм|см|кг)\b)|З(?=x[0-9])|З(?=mm\b)|(?<=[A-Z]-)З(?![%s])|(?<=[A-Z])З(?=[A-Z0-9З]|\b)|(?<=x)З)" % (CY, CY, CY, CY))
THREE_ALONE = re.compile(r"(?<![\w%s])З(?= (?:шт|мм|кг|кВт|Вт|роки|раза|рази|года|%%|В\b|А\b))" % CY)
def fix(t, l, known):
    """returns the corrected text and the number of native words that were typed partly in Latin; known(word): the word is in the dictionary of language l"""
    if not re.search('[%s]' % CY, t): return t, 0
    for r, b, w in PHRASE:
        if w in (0, l): t = r.sub(b, t)
    n = [0]
    def f(m):
        w = m.group(0)
        if w[0] == '&' or not re.search('[%sï]' % LT, w) and w not in FIX or not re.search('[%s]' % CY, w) and w != 'poppy': return w
        if w == 'poppy' and 'у poppy корпусі' not in t: return w
        if w in FIX: return FIX[w].replace('~', ' ')
        if w in LATIN: return w.translate(TO_LT)
        z = w.translate(TO_CY[l]); k = z.lower()
        if re.search('[%s]' % LT, z) or z in GLUE or not (known(k) or k in KNOWN): return w
        n[0] += 1; return z
    return WORD.sub(f, t), n[0]
def whole(t, l):
    """a text typed with many Latin look-alikes also holds whole words of that kind"""
    b, e = r'(?<![\w%s/-])' % CY, r'(?![\w%s/-])' % CY
    if l == 2:
        for x, y in (('Bec', 'Вес'), ('Bce', 'Все'), ('CTO', 'СТО'), ('co', 'со'), ('Co', 'Со'), ('HE', 'НЕ'), ('OC', 'ОС'), ('TC', 'ТС')): t = re.sub(b + x + e + r'(?! \()', y, t)
        for x, y in (('c', 'с'), ('a', 'а')): t = re.sub(b + x + '(?= )', y, t)
        for x, y in (('C', 'С'), ('B', 'В')): t = re.sub(r'(^\s*|[.;!?]\s+)%s(?= [а-яё])' % x, lambda m: m.group(1) + y, t)
    t = re.sub(b + r'TO(?= (?:мас|ол))', 'ТО', t)
    return re.sub(r'(?<=\d )B(?=[\s,;.)/&]|$)', 'В', t)
def three(t):
    t = re.sub(r'(?<![%s])ЗЗ(?![%s])' % (CY, CY), '33', t)
    for _ in (1, 2, 3): t = THREE.sub('3', t)
    return THREE_ALONE.sub('3', t)
