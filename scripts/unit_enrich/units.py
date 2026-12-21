"""units.py: English measured values of the maker -> RU and UK text without a translator. conv(s, lang) returns the text,
left(s) the Latin words that stay and need a translation."""
import re
U = {  # unit: (ru, uk)
 'mV': 'мВ', 'V': 'В', 'kV': 'кВ', 'KV': 'кВ', 'uV': 'мкВ', 'μV': 'мкВ', 'A': 'А', 'mA': 'мА', 'uA': 'мкА', 'μA': 'мкА', 'nA': 'нА', 'kA': 'кА',
 'Ω': 'Ом', 'mΩ': 'мОм', 'kΩ': 'кОм', 'KΩ': 'кОм', 'MΩ': 'МОм', 'GΩ': 'ГОм', 'TΩ': 'ТОм', 'μΩ': 'мкОм', 'uΩ': 'мкОм', 'F': 'Ф', 'nF': 'нФ', 'pF': 'пФ', 'μF': 'мкФ', 'uF': 'мкФ', 'mF': 'мФ',
 'H': 'Гн', 'mH': 'мГн', 'μH': 'мкГн', 'uH': 'мкГн', 'Hz': 'Гц', 'kHz': 'кГц', 'KHz': 'кГц', 'MHz': 'МГц', 'GHz': 'ГГц', 'mHz': 'мГц', 'μHz': 'мкГц', 'uHz': 'мкГц', 'W': 'Вт', 'kW': 'кВт', 'KW': 'кВт', 'mW': 'мВт',
 'VA': 'ВА', 'kVA': 'кВА', 'mm': 'мм', 'cm': 'см', 'm': 'м', 'km': 'км', 'μm': 'мкм', 'um': 'мкм', 'nm': 'нм', 'g': 'г', 'kg': 'кг', 'KG': 'кг', 'Kg': 'кг', 'ms': 'мс', 'ns': 'нс', 'μs': 'мкс', 'us': 'мкс', 'ps': 'пс',
 's': 'с', 'S': 'с', 'sec': 'с', 'seconds': 'с', 'dB': 'дБ', 'dBm': 'дБм', 'dBc/Hz': 'дБн/Гц', 'dBA': 'дБА', 'mAh': ('мАч', 'мА·год'), 'Ah': ('Ач', 'А·год'), 'Wh': ('Втч', 'Вт·год'), 'h': ('ч', 'год'), 'hours': ('ч', 'год'), 'Hours': ('ч', 'год'), 'hour': ('ч', 'год'),
 'min': ('мин', 'хв'), 'mins': ('мин', 'хв'), 'Min': ('мин', 'хв'), 'minutes': ('мин', 'хв'), 'minute': ('мин', 'хв'), 'minuets': ('мин', 'хв'), 'MSa/s': ('Мвыб/с', 'Мвиб/с'), 'Msa/s': ('Мвыб/с', 'Мвиб/с'), 'MS/s': ('Мвыб/с', 'Мвиб/с'),
 'GSa/s': ('Гвыб/с', 'Гвиб/с'), 'GS/s': ('Гвыб/с', 'Гвиб/с'), 'kSa/s': ('квыб/с', 'квиб/с'), 'Mpts': ('млн точек', 'млн точок'), 'Gpts': ('млрд точек', 'млрд точок'), 'kpts': ('тыс. точек', 'тис. точок'), 'Kpts': ('тыс. точек', 'тис. точок'), 'pts': ('точек', 'точок'),
 'wfms/s': ('осц./с', 'осц./с'), 'lux': 'лк', 'Lux': 'лк', 'rpm': ('об/мин', 'об/хв'), 'RPM': ('об/мин', 'об/хв'), 'times/s': ('раза/с', 'рази/с'), 'inch': ('дюйма', 'дюйма'), 'inches': ('дюйма', 'дюйма'), "''": ('дюйма', 'дюйма'), '"': ('дюйма', 'дюйма'),
 'bits': ('бит', 'біт'), 'bit': ('бит', 'біт'), 'pcs': 'шт.', 'counts': ('отсчетов', 'відліків'), 'count': ('отсчетов', 'відліків'), 'm/s': 'м/с', 'mg/m³': 'мг/м³', 'μg/m³': 'мкг/м³', 'mT': 'мТл', 'mbar': 'мбар', 'kPa': 'кПа', 'Pa': 'Па', 'MPa': 'МПа', 'bar': 'бар', 'A/μs': 'А/мкс', 'V/μs': 'В/мкс',
 'nS': 'нСм', 'mSv/h': ('мЗв/ч', 'мЗв/год'), 'μSv/h': ('мкЗв/ч', 'мкЗв/год'), 'uSv/h': ('мкЗв/ч', 'мкЗв/год'), 'VAC': 'В AC', 'VDC': 'В DC', 'Vrms': 'В (RMS)', 'Vpp': 'В (п-п)', 'mVpp': 'мВ (п-п)', 'mVrms': 'мВ (RMS)', 'digits': ('ед. мл. р.', 'од. мол. р.'), 'digital': ('ед. мл. р.', 'од. мол. р.'),
 'hPa': 'гПа', 'mrad': 'мрад', 'segment': ('сегмент', 'сегмент'), 'segments': ('сегментов', 'сегментів'), 'x': '×', 'mAH': ('мАч', 'мА·год'), 'inHg': 'дюйм рт. ст.', 'kVAr': 'квар', 'kvar': 'квар', 'kVAR': 'квар', 'kWh': ('кВтч', 'кВт·год'), 'groups': ('групп', 'груп'), 'sets': ('наборов', 'наборів'), 'pixels': ('пикс.', 'пікс.')}
KEYS = sorted(U, key=len, reverse=True)
PAT = re.compile(r'(?<![A-Za-z])(\d(?:[\d.,]*\d)?)\s?(' + '|'.join(re.escape(k) for k in KEYS) + r')(?![A-Za-zΩ0-9])')
WORDS = [(r'\baccuracy\b', 'погрешность', 'похибка'), (r'\bstep\b', 'шаг', 'крок'), (r'\bAround\b|\babout\b|\bapprox\.?', 'около', 'близько'), (r'\bManual\b$', 'Ручной', 'Ручний'), (r'^Auto(matic)?$', 'Автоматический', 'Автоматичний'), (r'^linear$', 'Линейный', 'Лінійний'),
 (r'\bbatter(y|ies)\b', 'батарея', 'батарея'), (r'\boptional\b', 'опция', 'опція'), (r'\bLCD\b', 'ЖК', 'РК'), (r'\bVoltage(?=:)', 'напряжение', 'напруга'), (r'\bCurrent(?=:)', 'ток', 'струм'), (r'\btouch screen\b', 'сенсорный', 'сенсорний'),
 (r'\bto\b(?= *-?\d)', 'до', 'до'), (r'\bup to\b', 'до', 'до'), (r'\band\b', 'и', 'та'), (r'\bor\b', 'или', 'або'), (r'\bSingle\b$', 'Одинарный', 'Одинарний')]
KEEP = re.compile(r'^(USB|LAN|RS|TFT|CAT|II|III|IV|AAA|AA|LR\d*|R\d+|CR\d+|NEDA|LED|AC|DC|CH\d*|RMS|True|WiFi|Wi|Fi|Bluetooth|Type|IP\d+|SCPI|GPIB|HDMI|VGA|Host|Device|host|device|TTL|I|O|LXI|SD|TF|microSD|PC|iOS|Android|QC|PD|NTC|LoZ|NCV|PT\d+|RJ\d+|BNC|SMA|CAN|LIN|SPI|UART|I2C|IQ|CW|RH|AM|FM|PM|FSK|ASK|PSK|MSK|QPSK|APP|HD|IPS|VOx|K|J|T|E|C|F|X|Y|Z|PV|MPPT|OTDR|FC|SC|ST|LC|UT\w*|UPO\w*|TRMS|RBW|VBW|EN|IEC|FC|CE|ppm|Ch|L|N|PE|R|D|U|V|A|W|DIN|DB\d*|Mini|USBTMC|PM\d*|TVOC|CO|CO2|HCHO|WVGA|AMOLED|OLED|MIL|STD|H|M|EXT|BUS|Tx|Rx|MODBUS|Modbus|GHz|NETD|mK|IFOV|FOV)$')
def fahr(s):
    """Fahrenheit twins of Celsius values are dropped"""
    s = re.sub(r'-?\d+\s*[~-]\s*\d+\s*\u00b0F\s*\((-?\d[^()]*\u00b0C)\)', r'\1', s)
    if '\u00b0C' not in s and '\u00b0F' in s: return s
    s = re.sub(r'\s*\([^()]*\u00b0F[^()]*\)', '', s)
    return re.sub(r'\s*[/;]\s*\u00b1?\(?-?\s*[\d.,%+ ]+(?:\u00b0F?)?\)?(?:\s*[~-]\s*-?[\d.,]+)?\s*\u00b0F', '', s)
def conv(s, l):
    i = 0 if l == 'ru' else 1; s = fahr(s)
    s = re.sub(r'(\d)\s*\*\s*(?=[\dA-Z])', r'\1 x ', s.replace('\u2162', ' III').replace('\u2163', ' IV'))
    t = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', ' ', s)
    t = re.sub(r'(\d[\d.]*)\s*(?:inch(?:es)?|\'\'|")\s+(?=[A-Z])', lambda m: m.group(1).replace('.', ',') + ('-дюймовый ' if i == 0 else '-дюймовий '), t)
    def f(m): u = U[m.group(2)]; u = u if isinstance(u, str) else u[i]; return m.group(1).replace('.', ',') + (' ' if u != '×' else ' ') + u
    prev = None
    while prev != t: prev = t; t = PAT.sub(f, t)
    for p, r, u in WORDS: t = re.sub(p, r if i == 0 else u, t)
    t = re.sub(r'(?<=\d)\.(?=\d)', ',', t); t = re.sub(r' ×(?=\d)', ' × ', t); t = re.sub(r'(?<=\d) ?x ?(?=\d)', ' × ', t); t = re.sub(r'\s*\*\s*(?=\d)', ' × ', t)
    t = re.sub(r'(?<![A-Za-z])[xX](?![A-Za-z])', '×', t); t = re.sub(r'(?<=[А-Яа-яі\d)])\s*×\s*(?=\d)', ' × ', t); t = re.sub(r', (погрешность|похибка) (?=[±(<])', '; ', t); t = re.sub(r'(\d) ?°C', r'\1 °C', t); t = re.sub(r'(?<=[А-Яа-яі])/(?=\d)', ' / ', t); t = re.sub(r'(?<=[А-Яа-яі%])([:,;])(?=[^\s\d])', r'\1 ', t); t = re.sub(r'(?<=[А-Яа-яіA-Z])\((?=[а-яі])', ' (', t); t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'(?<=[А-Яа-я]),(?=\d)', ', ', t)
    t = re.sub(r'(?<![\d,])(\d+(?:,\d+)? В(?: A{2,4}| \([\w/]+\))?) (батарея)', r'\2 \1', t)
    return t.strip()
def left(s):
    t = conv(s, 'ru'); return [w for w in re.findall(r'[A-Za-zΩ]+\d*', t) if not KEEP.match(w)]
