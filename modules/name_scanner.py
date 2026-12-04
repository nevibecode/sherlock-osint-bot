"""
Name / Full OSINT Module — максимальный сбор данных по имени.
Ищет: соцсети, мессенджеры, чаты, форумы, утечки, адреса,
телефоны, email, фото, документы, суды, компании, образование.
"""

import asyncio
import logging
import re
from dataclasses import dataclass, field
from html import escape
from urllib.parse import quote_plus

logger = logging.getLogger(__name__)


@dataclass
class NameResult:
    full_name: str
    social_links: list[dict] = field(default_factory=list)
    messenger_links: list[dict] = field(default_factory=list)
    google_dorks: list[dict] = field(default_factory=list)
    leak_links: list[dict] = field(default_factory=list)
    public_records: list[dict] = field(default_factory=list)
    forum_links: list[dict] = field(default_factory=list)
    image_search: list[dict] = field(default_factory=list)
    business_links: list[dict] = field(default_factory=list)
    court_links: list[dict] = field(default_factory=list)
    edu_links: list[dict] = field(default_factory=list)
    osint_bots: list[dict] = field(default_factory=list)
    possible_usernames: list[str] = field(default_factory=list)
    success: bool = True
    error: str = ""


# ═══════════════════════════════════════════════
#  SOCIAL MEDIA — поиск профилей
# ═══════════════════════════════════════════════

SOCIAL_PLATFORMS = [
    {"name": "Facebook", "url": "https://www.facebook.com/search/people/?q={}", "icon": "πŸ"΅"},
    {"name": "Twitter/X", "url": "https://twitter.com/search?q={}&f=user", "icon": "🐦"},
    {"name": "LinkedIn", "url": "https://www.linkedin.com/search/results/people/?keywords={}", "icon": "πŸ'Ό"},
    {"name": "VK", "url": "https://vk.com/search?c%5Bq%5D={}&c%5Bsection%5D=people", "icon": "πŸ"Ή"},
    {"name": "OK.ru", "url": "https://ok.ru/search?st.query={}&st.cmd=allResults&st.grmode=Groups&st.mode=People", "icon": "πŸŸ "},
    {"name": "TikTok", "url": "https://www.tiktok.com/search/user?q={}", "icon": "🎡"},
    {"name": "Reddit", "url": "https://www.reddit.com/search/?q={}&type=user", "icon": "πŸ€–"},
    {"name": "GitHub", "url": "https://github.com/search?q={}&type=users", "icon": "🐱"},
    {"name": "YouTube", "url": "https://www.youtube.com/results?search_query={}", "icon": "πŸ"Ί"},
    {"name": "Pinterest", "url": "https://www.pinterest.com/search/users/?q={}", "icon": "πŸ"Œ"},
    {"name": "Twitch", "url": "https://www.twitch.tv/search?term={}&type=channels", "icon": "πŸ'œ"},
    {"name": "MyMail.ru", "url": "https://my.mail.ru/cgi-bin/my/search?q={}&type=people", "icon": "πŸ"¨"},
    {"name": "Badoo", "url": "https://badoo.com/search/?q={}", "icon": "πŸ'›"},
    {"name": "Snapchat", "url": "https://www.snapchat.com/add/{}", "icon": "πŸ'»", "username_only": True},
    {"name": "Medium", "url": "https://medium.com/search?q={}", "icon": "πŸ""},
    {"name": "Quora", "url": "https://www.quora.com/search?q={}", "icon": "❓"},
    {"name": "Flickr", "url": "https://www.flickr.com/search/people/?q={}", "icon": "πŸ"·"},
    {"name": "DeviantArt", "url": "https://www.deviantart.com/search?q={}", "icon": "🎨"},
    {"name": "SoundCloud", "url": "https://soundcloud.com/search/people?q={}", "icon": "🎢"},
    {"name": "Steam", "url": "https://steamcommunity.com/search/users/#text={}", "icon": "🎮"},
    {"name": "HabrΠ°", "url": "https://habr.com/ru/search/?q={}&target_type=users", "icon": "πŸ'»"},
    {"name": "Pikabu", "url": "https://pikabu.ru/search?q={}", "icon": "πŸ–ΌοΈ"},
]

# ═══════════════════════════════════════════════
#  MESSENGERS — чаты, каналы, группы
# ═══════════════════════════════════════════════

MESSENGER_SEARCH = [
    {"name": "Telegram (tgstat)", "url": "https://tgstat.ru/search?q={}", "icon": "✈️"},
    {"name": "Telegram (tlgrm)", "url": "https://tlgrm.ru/search?q={}", "icon": "✈️"},
    {"name": "Telegram (Lyzem)", "url": "https://lyzem.com/search?q={}", "icon": "✈️"},
    {"name": "Telegram (tg-me)", "url": "https://tg-me.com/search?q={}", "icon": "✈️"},
    {"name": "WhatsApp (Google)", "url": "https://www.google.com/search?q=site:chat.whatsapp.com+\"{}\"", "icon": "πŸ'¬"},
    {"name": "Discord (Google)", "url": "https://www.google.com/search?q=site:discord.gg+OR+site:discord.com+\"{}\"", "icon": "πŸ'¬"},
    {"name": "Viber (Google)", "url": "https://www.google.com/search?q=site:viber.com+\"{}\"", "icon": "πŸ'œ"},
    {"name": "Signal (Google)", "url": "https://www.google.com/search?q=site:signal.group+\"{}\"", "icon": "πŸ"'"},
]

# ═══════════════════════════════════════════════
#  GOOGLE DORKS — глубокий поиск
# ═══════════════════════════════════════════════

GOOGLE_DORKS = [
    {"label": "πŸ" Общий поиск", "query": '"{}"'},
    {"label": "πŸ"‹ Документы", "query": '"{}" filetype:pdf OR filetype:doc OR filetype:xlsx OR filetype:csv'},
    {"label": "πŸ"§ Утечки email", "query": '"{}" email OR "@gmail.com" OR "@mail.ru" OR "@yandex.ru"'},
    {"label": "πŸ"± Телефон", "query": '"{}" phone OR tel OR mobile OR "+7" OR "+1"'},
    {"label": "🏠 Адрес/Локация", "query": '"{}" address OR адрСс OR Π³ΠΎΡ€ΠΎΠ΄ OR ΡƒΠ»ΠΈΡ†Π° OR Π΄ΠΎΠΌ OR city OR street'},
    {"label": "πŸ'Ό LinkedIn", "query": 'site:linkedin.com/in "{}"'},
    {"label": "πŸ"΅ Facebook посты", "query": 'site:facebook.com "{}"'},
    {"label": "🐦 Twitter/X посты", "query": 'site:twitter.com OR site:x.com "{}"'},
    {"label": "πŸ"Ή VK посты", "query": 'site:vk.com "{}"'},
    {"label": "✈️ Telegram", "query": 'site:t.me "{}" OR site:tgstat.ru "{}"'},
    {"label": "πŸ"° Новости", "query": '"{}" site:ria.ru OR site:tengrinews.kz OR site:zakon.kz OR site:nur.kz'},
    {"label": "πŸ—žοΈ Новости EN", "query": '"{}" site:reuters.com OR site:bbc.com OR site:forbes.com'},
    {"label": "🏒 Компании/Бизнес", "query": '"{}" CEO OR founder OR director OR Π΄ΠΈΡ€Π΅ΠΊΡ‚ΠΎΡ€ OR учрСдитСль OR ООО OR ИП OR ΠΠ"'},
    {"label": "βš–οΈ Суды", "query": '"{}" суд OR иск OR Π΄Π΅Π»ΠΎ OR ΠΏΡ€ΠΈΠ³ΠΎΠ²ΠΎΡ€ OR court OR lawsuit'},
    {"label": "πŸ"" Утечки/Пасты", "query": '"{}" site:pastebin.com OR site:justpaste.it OR site:ghostbin.com OR leak OR breach'},
    {"label": "πŸ—‚οΈ Π€ΠΎΡ€ΡƒΠΌΡ‹", "query": '"{}" site:forum OR site:boards OR inurl:forum OR inurl:thread'},
    {"label": "🏫 ОбразованиС", "query": '"{}" site:edu OR university OR student OR alumni OR выпускник OR олимпиада'},
    {"label": "πŸ"Έ Π€ΠΎΡ‚ΠΎ", "query": '"{}" site:instagram.com OR site:flickr.com OR site:500px.com'},
    {"label": "πŸ—ΊοΈ ΠšΠ°Ρ€Ρ‚Ρ‹/ΠžΡ‚Π·Ρ‹Π²Ρ‹", "query": '"{}" site:google.com/maps OR site:2gis.kz OR site:yandex.ru/maps OR ΠΎΡ‚Π·Ρ‹Π²'},
    {"label": "πŸ'° Финансы", "query": '"{}" salary OR Π·Π°Ρ€ΠΏΠ»Π°Ρ‚Π° OR income OR donation OR Π΄ΠΎΡ…ΠΎΠ΄'},
    {"label": "πŸ" Π'Π΅Π· ΠΊΠ°Π²Ρ‹Ρ‡Π΅ΠΊ", "query": "{} ΠΎΡ‚Π·Ρ‹Π² OR review OR profile OR profil"},
    {"label": "πŸ"‚ ΠšΡΡˆ Google", "query": 'cache:google.com "{}"'},
    {"label": "πŸ—ƒοΈ Archive.org", "query": 'site:web.archive.org "{}"'},
    {"label": "πŸ" Резюмэ/CV", "query": '"{}" site:hh.ru OR site:headhunter OR site:superjob.ru OR resume OR CV'},
    {"label": "🏘️ НСдвиТимость", "query": '"{}" site:krisha.kz OR site:olx.kz OR site:avito.ru OR site:cian.ru'},
    {"label": "πŸš— Авто", "query": '"{}" site:kolesa.kz OR site:auto.ru OR site:drom.ru'},
]

# ═══════════════════════════════════════════════
#  LEAK / BREACH — ΡƒΡ‚Π΅Ρ‡ΠΊΠΈ Π΄Π°Π½Π½Ρ‹Ρ…
# ═══════════════════════════════════════════════

LEAK_SEARCH = [
    {"name": "Have I Been Pwned", "url": "https://haveibeenpwned.com/unifiedsearch/{}", "icon": "πŸ""},
    {"name": "DeHashed", "url": "https://dehashed.com/search?query={}", "icon": "πŸ"""},
    {"name": "LeakCheck", "url": "https://leakcheck.io/search?query={}", "icon": "πŸ"‚"},
    {"name": "IntelX", "url": "https://intelx.io/?s={}", "icon": "πŸ"Ž"},
    {"name": "Snusbase", "url": "https://snusbase.com/search?q={}", "icon": "πŸ""},
    {"name": "BreachDirectory", "url": "https://breachdirectory.org/search?q={}", "icon": "πŸ—‚οΈ"},
    {"name": "LeakPeek", "url": "https://leakpeek.com/search?q={}", "icon": "πŸ'€"},
]

# ═══════════════════════════════════════════════
#  PUBLIC RECORDS — ΠΏΡƒΠ±Π»ΠΈΡ‡Π½Ρ‹Π΅ записи
# ═══════════════════════════════════════════════

PUBLIC_RECORDS = [
    {"name": "Pipl", "url": "https://pipl.com/search/?q={}", "icon": "πŸ""},
    {"name": "ThatsThem", "url": "https://thatsthem.com/name/{}", "icon": "🏠", "slug": True},
    {"name": "Whitepages", "url": "https://www.whitepages.com/name/{}", "icon": "πŸ"–", "slug": True},
    {"name": "PeekYou", "url": "https://www.peekyou.com/{}", "icon": "πŸ'€", "slug": True},
    {"name": "Spokeo", "url": "https://www.spokeo.com/{}", "icon": "πŸ"Ž", "slug": True},
    {"name": "ZabaSearch", "url": "https://www.zabasearch.com/people/{}", "icon": "πŸ"Š", "slug": True},
    {"name": "FamilyTreeNow", "url": "https://www.familytreenow.com/search/genealogy/results?first={first}&last={last}", "icon": "🌳"},
    {"name": "TruePeopleSearch", "url": "https://www.truepeoplesearch.com/results?name={}", "icon": "πŸ"‹"},
    {"name": "FastPeopleSearch", "url": "https://www.fastpeoplesearch.com/name/{}", "icon": "⚑", "slug": True},
    {"name": "NumBuster", "url": "https://numbuster.com/search?q={}", "icon": "πŸ"²"},
    {"name": "Nomer.io", "url": "https://nomer.io/search?q={}", "icon": "πŸ"±"},
]

# ═══════════════════════════════════════════════
#  FORUMS — Ρ„ΠΎΡ€ΡƒΠΌΡ‹ ΠΈ сообщСства
# ═══════════════════════════════════════════════

FORUM_SEARCH = [
    {"name": "4PDA", "url": "https://4pda.to/forum/index.php?act=search&query={}", "icon": "πŸ"±"},
    {"name": "XDA", "url": "https://xdaforums.com/search/?q={}", "icon": "πŸ"§"},
    {"name": "RuTracker", "url": "https://www.google.com/search?q=site:rutracker.org+\"{}\"", "icon": "πŸ'Ώ"},
    {"name": "Bitcointalk", "url": "https://bitcointalk.org/index.php?action=search;search={}", "icon": "β‚Ώ"},
    {"name": "Drive2", "url": "https://www.drive2.ru/search/?q={}", "icon": "πŸš—"},
    {"name": "iXBT", "url": "https://forum.ixbt.com/search.cgi?q={}", "icon": "πŸ–₯️"},
]

# ═══════════════════════════════════════════════
#  IMAGE SEARCH — поиск ΠΏΠΎ Ρ„ΠΎΡ‚ΠΎ / Π»ΠΈΡ†Ρƒ
# ═══════════════════════════════════════════════

IMAGE_SEARCH = [
    {"name": "Google Images", "url": "https://www.google.com/search?q={}&tbm=isch", "icon": "πŸ–ΌοΈ"},
    {"name": "Yandex Images", "url": "https://yandex.ru/images/search?text={}", "icon": "🟑"},
    {"name": "TinEye", "url": "https://tineye.com/search?url={}", "icon": "πŸ""},
    {"name": "PimEyes", "url": "https://pimeyes.com/", "icon": "πŸ'οΈ", "manual": True},
    {"name": "FaceCheck.ID", "url": "https://facecheck.id/", "icon": "πŸ'€", "manual": True},
    {"name": "Search4faces", "url": "https://search4faces.com/", "icon": "πŸ"·", "manual": True},
]

# ═══════════════════════════════════════════════
#  BUSINESS — бизнСс ΠΈ ΠΊΠΎΠΌΠΏΠ°Π½ΠΈΠΈ
# ═══════════════════════════════════════════════

BUSINESS_SEARCH = [
    {"name": "ЕГРЮЛ (RU)", "url": "https://egrul.nalog.ru/index.html", "icon": "🏒", "manual": True},
    {"name": "Rusprofile", "url": "https://www.rusprofile.ru/search?query={}", "icon": "πŸ"Š"},
    {"name": "СБИС", "url": "https://sbis.ru/contragents?searchQuery={}", "icon": "πŸ"‹"},
    {"name": "List-org", "url": "https://www.list-org.com/search?val={}", "icon": "πŸ"‚"},
    {"name": "OpenCorporates", "url": "https://opencorporates.com/companies?q={}", "icon": "🌐"},
    {"name": "CompanyCheck", "url": "https://companycheck.co.uk/search?q={}", "icon": "πŸ‡¬πŸ‡§"},
    {"name": "Kompra.kz (KZ)", "url": "https://kompra.kz/search?q={}", "icon": "πŸ‡°πŸ‡Ώ"},
    {"name": "Adata.kz (KZ)", "url": "https://adata.kz/search?query={}", "icon": "πŸ‡°πŸ‡Ώ"},
]

# ═══════════════════════════════════════════════
#  COURTS — ΡΡƒΠ΄Π΅Π±Π½Ρ‹Π΅ записи
# ═══════════════════════════════════════════════

COURT_SEARCH = [
    {"name": "Π'ΡƒΠ΄Π΅Π±Π½Ρ‹Π΅ Ρ€Π΅ΡˆΠ΅Π½ΠΈΡ РФ", "url": "https://sudact.ru/regular/doc/?regular-txt={}", "icon": "βš–οΈ"},
    {"name": "Π'ΡƒΠ΄ΠΎΠ² нСт (RU)", "url": "https://sudrf.ru/index.php?id=300#sp", "icon": "🏛️", "manual": True},
    {"name": "ΠŸΡ€Π°Π²ΠΎ.ΠΊΠ·", "url": "https://www.google.com/search?q=site:office.sud.kz+\"{}\"", "icon": "πŸ‡°πŸ‡Ώ"},
    {"name": "CourtListener (US)", "url": "https://www.courtlistener.com/?q={}&type=r", "icon": "πŸ‡ΊπŸ‡Έ"},
    {"name": "PACER (US)", "url": "https://www.google.com/search?q=site:pacer.gov+\"{}\"", "icon": "πŸ‡ΊπŸ‡Έ"},
    {"name": "NSDC Sanctions", "url": "https://sanctions-t.rnbo.gov.ua/apis/search?name={}", "icon": "πŸ‡ΊπŸ‡¦"},
]

# ═══════════════════════════════════════════════
#  EDUCATION — ΠΎΠ±Ρ€Π°Π·ΠΎΠ²Π°Π½ΠΈΠ΅
# ═══════════════════════════════════════════════

EDU_SEARCH = [
    {"name": "Google Scholar", "url": "https://scholar.google.com/scholar?q={}", "icon": "πŸŽ""},
    {"name": "ResearchGate", "url": "https://www.researchgate.net/search/researcher?q={}", "icon": "πŸ"¬"},
    {"name": "Academia.edu", "url": "https://www.academia.edu/search?q={}", "icon": "πŸ"š"},
    {"name": "ORCID", "url": "https://orcid.org/orcid-search/search?searchQuery={}", "icon": "🌐"},
    {"name": "eNTU (KZ)", "url": "https://www.google.com/search?q=site:enu.kz+OR+site:kaznu.kz+OR+site:iitu.edu.kz+\"{}\"", "icon": "πŸ‡°πŸ‡Ώ"},
]

# ═══════════════════════════════════════════════
#  OSINT BOTS — Telegram Π±ΠΎΡ‚Ρ‹
# ═══════════════════════════════════════════════

OSINT_BOTS = [
    {"name": "Eye of God", "url": "https://t.me/eyeofgoddev", "icon": "πŸ'οΈ", "desc": "Π'ΠΈΠ³ ΠΎΡΠΈΠ½Ρ‚ Π±ΠΎΡ‚ — поиск ΠΏΠΎ Ρ‚Π΅Π»Π΅Ρ„ΠΎΠ½Ρƒ, ΠΈΠΌΠ΅Π½ΠΈ, Π°Π²Ρ‚ΠΎ"},
    {"name": "Quick OSINT", "url": "https://t.me/QuickOSINT_bot", "icon": "⚑", "desc": "Быстрый поиск ΠΏΠΎ Ρ‚Π΅Π»Π΅Ρ„ΠΎΠ½Ρƒ, email, ΠΈΠΌΠ΅Π½ΠΈ"},
    {"name": "Himera Search", "url": "https://t.me/HimeraSearch_bot", "icon": "πŸ"₯", "desc": "Поиск ΠΏΠΎ Π±Π°Π·Π°ΠΌ Π΄Π°Π½Π½Ρ‹Ρ…"},
    {"name": "USERsbox", "url": "https://t.me/usersbox_bot", "icon": "πŸ"¦", "desc": "Email, Ρ‚Π΅Π»Π΅Ρ„ΠΎΠ½, ID, имя"},
    {"name": "Insight", "url": "https://t.me/eyeofgoddev", "icon": "πŸ"Ž", "desc": "OSINT ΠΏΠΎ Ρ‚Π΅Π»Π΅Ρ„ΠΎΠ½Ρƒ ΠΈ ΠΈΠΌΠ΅Π½ΠΈ"},
    {"name": "GetContact Bot", "url": "https://t.me/getcontact_real_bot", "icon": "πŸ"²", "desc": "ΠŸΠΎΠΊΠ°Π·Ρ‹Π²Π°Π΅Ρ‚ ΠΊΠ°ΠΊ записан Π½ΠΎΠΌΠ΅Ρ€ Π² ΠΊΠΎΠ½Ρ‚Π°ΠΊΡ‚Π°Ρ…"},
    {"name": "TeleSINT", "url": "https://t.me/teaborneo_bot", "icon": "✈️", "desc": "Поиск Π°ΠΊΠΊΠ°ΡƒΠ½Ρ‚Π° Telegram ΠΏΠΎ Ρ‚Π΅Π»Π΅Ρ„ΠΎΠ½Ρƒ"},
    {"name": "Aвтоном", "url": "https://t.me/AvtonomBot", "icon": "πŸš—", "desc": "Поиск ΠΏΠΎ Π½ΠΎΠΌΠ΅Ρ€Ρƒ Π°Π²Ρ‚ΠΎ / VIN"},
]


def _generate_usernames(first: str, last: str) -> list[str]:
    """Generate possible usernames from first + last name."""
    first = first.lower().strip()
    last = last.lower().strip()

    if not first or not last:
        return [first or last] if (first or last) else []

    combos = [
        f"{first}{last}", f"{first}.{last}", f"{first}_{last}", f"{first}-{last}",
        f"{last}{first}", f"{last}.{first}", f"{last}_{first}",
        f"{first}{last[0]}", f"{first[0]}{last}", f"{first[0]}.{last}",
        f"{first}{last[:3]}", f"{last}{first[0]}",
        f"{first[0]}{last[0]}", f"{first[:3]}{last}", f"{last[:3]}{first}",
    ]

    translit_map = {
        'а': 'a', 'б': 'b', 'Π²': 'v', 'Π³': 'g', 'Π΄': 'd', 'Π΅': 'e',
        'Ρ'': 'yo', 'ТС': 'zh', 'Π·': 'z', 'ΠΈ': 'i', 'ΠΉ': 'y', 'ΠΊ': 'k',
        'Π»': 'l', 'ΠΌ': 'm', 'Π½': 'n', 'ΠΎ': 'o', 'ΠΏ': 'p', 'Ρ€': 'r',
        'с': 's', 'Ρ‚': 't', 'у': 'u', 'Ρ„': 'f', 'Ρ…': 'kh', 'Ρ†': 'ts',
        'Ρ‡': 'ch', 'ш': 'sh', 'Ρ‰': 'sch', 'ΡŠ': '', 'Ρ‹': 'y', 'ΡŒ': '',
        'э': 'e', 'ΡŽ': 'yu', 'я': 'ya',
        'Τ'': 'g', 'Τ›': 'q', 'Τ£': 'u', 'Ρ–': 'i', 'Τ―': 'u', 'Τ»': 'n', 'Ρ»': 'h',
    }

    def transliterate(text: str) -> str:
        return "".join(translit_map.get(ch, ch) for ch in text.lower())

    has_cyrillic = bool(re.search(r'[Π°-яёТ'Τ›Τ£Ρ–Τ―Τ»Ρ»]', first + last, re.IGNORECASE))

    if has_cyrillic:
        tf, tl = transliterate(first), transliterate(last)
        combos += [
            f"{tf}{tl}", f"{tf}.{tl}", f"{tf}_{tl}", f"{tl}{tf}",
            f"{tf[0]}{tl}", f"{tf}{tl[0]}", f"{tf[0]}.{tl}",
            f"{tl}.{tf}", f"{tl}_{tf}", f"{tf[:3]}{tl}",
        ]

    seen = set()
    return [c for c in combos if c.strip() and c not in seen and not seen.add(c)]


async def scan_name(full_name: str) -> NameResult:
    """Full OSINT scan by name."""
    full_name = full_name.strip()
    result = NameResult(full_name=full_name)

    if not full_name or len(full_name) < 2:
        result.success = False
        result.error = "Имя слишком короткоС"
        return result

    try:
        encoded = quote_plus(full_name)
        name_slug = full_name.lower().replace(" ", "-")
        parts = full_name.split()
        first = parts[0] if parts else ""
        last = parts[-1] if len(parts) > 1 else ""

        # 1. Social media
        for p in SOCIAL_PLATFORMS:
            if p.get("username_only"):
                continue
            result.social_links.append({
                "name": p["name"], "icon": p["icon"],
                "url": p["url"].format(encoded),
            })

        # 2. Messengers / chats
        for m in MESSENGER_SEARCH:
            result.messenger_links.append({
                "name": m["name"], "icon": m["icon"],
                "url": m["url"].format(encoded if "{}" in m["url"] else quote_plus(full_name)),
            })

        # 3. Google dorks
        for d in GOOGLE_DORKS:
            query = d["query"].format(full_name)
            result.google_dorks.append({
                "label": d["label"], "query": query,
                "url": f"https://www.google.com/search?q={quote_plus(query)}",
            })

        # 4. Leaks
        for l in LEAK_SEARCH:
            result.leak_links.append({
                "name": l["name"], "icon": l["icon"],
                "url": l["url"].format(encoded),
            })

        # 5. Public records
        for r in PUBLIC_RECORDS:
            if "{first}" in r["url"]:
                url = r["url"].format(first=quote_plus(first), last=quote_plus(last))
            elif r.get("slug"):
                url = r["url"].format(name_slug)
            else:
                url = r["url"].format(encoded)
            result.public_records.append({"name": r["name"], "icon": r["icon"], "url": url})

        # 6. Forums
        for f in FORUM_SEARCH:
            result.forum_links.append({
                "name": f["name"], "icon": f["icon"],
                "url": f["url"].format(encoded),
            })

        # 7. Image search
        for img in IMAGE_SEARCH:
            entry = {"name": img["name"], "icon": img["icon"], "url": img["url"].format(encoded)}
            if img.get("manual"):
                entry["note"] = "Загрузи Ρ„ΠΎΡ‚ΠΎ вручную"
            result.image_search.append(entry)

        # 8. Business
        for b in BUSINESS_SEARCH:
            entry = {"name": b["name"], "icon": b["icon"], "url": b["url"].format(encoded)}
            if b.get("manual"):
                entry["note"] = "Π Π²Ρ‡Π½ΡƒΡŽ"
            result.business_links.append(entry)

        # 9. Courts
        for c in COURT_SEARCH:
            entry = {"name": c["name"], "icon": c["icon"], "url": c["url"].format(encoded)}
            if c.get("manual"):
                entry["note"] = "Π Π²Ρ‡Π½ΡƒΡŽ"
            result.court_links.append(entry)

        # 10. Education
        for e in EDU_SEARCH:
            result.edu_links.append({
                "name": e["name"], "icon": e["icon"],
                "url": e["url"].format(encoded),
            })

        # 11. OSINT bots
        for bot in OSINT_BOTS:
            result.osint_bots.append({
                "name": bot["name"], "icon": bot["icon"],
                "url": bot["url"], "desc": bot.get("desc", ""),
            })

        # 12. Usernames
        result.possible_usernames = _generate_usernames(first, last)

    except Exception as e:
        logger.error(f"Name scan error: {e}", exc_info=True)
        result.success = False
        result.error = str(e)

    return result


def format_name_results(result: NameResult) -> str:
    """Format full OSINT results for Telegram HTML. Returns list of message parts."""
    if not result.success:
        return f"❌ <b>Ошибка:</b> {escape(result.error)}"

    lines = [
        f"πŸ'€ <b>ПОЛНЫЙ OSINT: {escape(result.full_name)}</b>",
        "",
    ]

    # ── Social media ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("🌐 <b>Π'ΠΎΡ†ΠΈΠ°Π»ΡŒΠ½Ρ‹Π΅ сСти ({} ΠΏΠ»Π°Ρ‚Ρ„ΠΎΡ€ΠΌ):</b>".format(len(result.social_links)))
    lines.append("")
    for s in result.social_links:
        lines.append(f" {s['icon']} <a href=\"{s['url']}\">{escape(s['name'])}</a>")
    lines.append("")

    # ── Messengers ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ'¬ <b>ΠœΠ΅ΡΡΠ΅Π½Π΄ΠΆΠ΅Ρ€Ρ‹ / Π§Π°Ρ‚Ρ‹ / Каналы:</b>")
    lines.append("")
    for m in result.messenger_links:
        lines.append(f" {m['icon']} <a href=\"{m['url']}\">{escape(m['name'])}</a>")
    lines.append("")

    # ── Google dorks ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ" <b>Google Dorks ({} запросов):</b>".format(len(result.google_dorks)))
    lines.append("")
    for d in result.google_dorks:
        lines.append(f" {d['label']}")
        lines.append(f" <a href=\"{d['url']}\">[ Π'ΠΊΡ€Ρ‹Ρ‚Ρ‹ΠΉ поиск ]</a>")
        lines.append("")

    # ── Leaks ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ"" <b>Π'Π°Π·Ρ‹ ΡƒΡ‚Π΅Ρ‡Π΅ΠΊ:</b>")
    lines.append("")
    for l in result.leak_links:
        lines.append(f" {l['icon']} <a href=\"{l['url']}\">{escape(l['name'])}</a>")
    lines.append("")

    # ── Public records ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ"‚ <b>ΠŸΡƒΠ±Π»ΠΈΡ‡Π½Ρ‹Π΅ записи / Π'Π΅Π»Ρ‹Π΅ страницы:</b>")
    lines.append("")
    for r in result.public_records:
        lines.append(f" {r['icon']} <a href=\"{r['url']}\">{escape(r['name'])}</a>")
    lines.append("")

    # ── Forums ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ—‚οΈ <b>Π€ΠΎΡ€ΡƒΠΌΡ‹ ΠΈ сообщСства:</b>")
    lines.append("")
    for f in result.forum_links:
        lines.append(f" {f['icon']} <a href=\"{f['url']}\">{escape(f['name'])}</a>")
    lines.append("")

    # ── Image search ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ"Έ <b>Поиск ΠΏΠΎ Ρ„ΠΎΡ‚ΠΎ / Π»ΠΈΡ†Ρƒ:</b>")
    lines.append("")
    for img in result.image_search:
        note = f" <i>({img['note']})</i>" if img.get("note") else ""
        lines.append(f" {img['icon']} <a href=\"{img['url']}\">{escape(img['name'])}</a>{note}")
    lines.append("")

    # ── Business ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("🏒 <b>Бизнас / ΠΊΠΎΠΌΠΏΠ°Π½ΠΈΠΈ:</b>")
    lines.append("")
    for b in result.business_links:
        note = f" <i>({b['note']})</i>" if b.get("note") else ""
        lines.append(f" {b['icon']} <a href=\"{b['url']}\">{escape(b['name'])}</a>{note}")
    lines.append("")

    # ── Courts ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("βš–οΈ <b>Π'ΡƒΠ΄Π΅Π±Π½Ρ‹Π΅ записи:</b>")
    lines.append("")
    for c in result.court_links:
        note = f" <i>({c['note']})</i>" if c.get("note") else ""
        lines.append(f" {c['icon']} <a href=\"{c['url']}\">{escape(c['name'])}</a>{note}")
    lines.append("")

    # ── Education ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸŽ" <b>ОбразованиС / Π½Π°ΡƒΠΊΠ°:</b>")
    lines.append("")
    for e in result.edu_links:
        lines.append(f" {e['icon']} <a href=\"{e['url']}\">{escape(e['name'])}</a>")
    lines.append("")

    # ── OSINT Bots ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ€– <b>OSINT Π±ΠΎΡ‚Ρ‹ (Telegram):</b>")
    lines.append("")
    for bot in result.osint_bots:
        desc = f" β€" <i>{bot['desc']}</i>" if bot.get("desc") else ""
        lines.append(f" {bot['icon']} <a href=\"{bot['url']}\">{escape(bot['name'])}</a>{desc}")
    lines.append("")

    # ── Possible usernames ──
    if result.possible_usernames:
        lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
        lines.append("πŸ†" <b>ВозмоТныС username'ы:</b>")
        lines.append("")
        usernames_text = " ".join(f"<code>{escape(u)}</code>" for u in result.possible_usernames[:20])
        lines.append(f" {usernames_text}")
        lines.append("")
        lines.append(" πŸ'' <i>Π'ΠΊΠΎΠΏΠΈΡ€ΡƒΠΉ username ΠΈ ΠΎΡ‚ΠΏΡ€Π°Π²ΡŒ Π±ΠΎΡ‚Ρƒ для скана ΠΏΠΎ 500+ сайтам</i>")
        lines.append("")

    # ── Tips ──
    lines.append("β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•β•")
    lines.append("πŸ'' <b>Π'ΠΎΠ²Π΅Ρ‚Ρ‹:</b>")
    lines.append(" β€' Π'ΠΊΠΎΠΏΠΈΡ€ΡƒΠΉ username β†' ΠΎΡ‚ΠΏΡ€Π°Π²ΡŒ Π±ΠΎΡ‚Ρƒ Π΄Π»Ρ Π³Π»ΡƒΠ±ΠΎΠΊΠΎΠ³ΠΎ скана (Maigret)")
    lines.append(" β€' ΠŸΠΎΠΏΡ€ΠΎΠ±ΡƒΠΉ Ρ€Π°Π·Π½Ρ‹Π΅ написания ΠΈΠΌΠ΅Π½ΠΈ")
    lines.append(" β€' Π"ΠΎΠ±Π°Π²ΡŒ Π³ΠΎΡ€ΠΎΠ΄/страну для Π±ΠΎΠ»Π΅Π΅ Ρ‚ΠΎΡ‡Π½Ρ‹Ρ… Ρ€Π΅Π·ΡƒΠ»ΡŒΡ‚Π°Ρ‚ΠΎΠ²")
    lines.append(" β€' ΠŸΠΎΠΏΡ€ΠΎΠ±ΡƒΠΉ OSINT Π±ΠΎΡ‚Ρ‹ Π²Ρ‹ΡˆΠ΅ для Π³Π»ΡƒΠ±ΠΎΠΊΠΎΠ³ΠΎ поиска")

    return "\n".join(lines)
