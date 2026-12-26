// Multi-language configuration, UI strings, and curated examples for lilnormalizer Space.
// Adding a new language only requires adding one entry to window.NORM_LANGS.
"use strict";

window.NORM_LANGS = {
  pl: {
    code: "pl",
    flag: "🇵🇱",
    name: "Polski",
    htmlLang: "pl",
    modelRepo: "skypro1111/lilnormalizer-pl",
    datasetRepo: "skypro1111/lilnormalizer-pl-dataset",
    githubRepo: "skypro1111/lilnormalizer-pl",
    onnxBaseUrl: "https://huggingface.co/skypro1111/lilnormalizer-pl/resolve/main/onnx",
    rootConfigUrl: "https://huggingface.co/skypro1111/lilnormalizer-pl/resolve/main/config.json",
    defaultVersion: "v3",
    defaultText:
      "W 2020–2025 r. firma Delta sp. z o.o. zamontowała instalację o mocy 12,0 kWp (22,5 kWh/dobę) za 64 218,90 zł; biuro czynne pon.–pt. 8:00–16:00, ul. Marszałkowska 12A/3, 00-950 Warszawa.",
    ui: {
      pageTitle: "Polski normalizator tekstu — w przeglądarce",
      h1Main: "Normalizator tekstu TTS",
      h1Sub: "w przeglądarce",
      introHtml:
        "Czysto neuronowa werbalizacja liczb, dat, jednostek, walut, adresów, URL-i, skrótów prawnych i zapożyczeń z kontekstową odmianą przez przypadki przed TTS — bez wyrażeń regularnych i reguł. <strong>Model działa lokalnie w Twojej przeglądarce: tekst nigdzie nie jest wysyłany.</strong>",
      langLabel: "Język modelu",
      inputAria: "Polski tekst do normalizacji",
      placeholder: "Wpisz surowy tekst (liczby, daty, jednostki, skróty, adresy, URL…) lub wybierz przykład poniżej…",
      hotkeyHtml: "Naciśnij <code>Ctrl</code>+<code>Enter</code> (lub <code>⌘</code>+<code>Enter</code>), aby znormalizować.",
      clearBtn: "Wyczyść",
      catLabel: "Kategoria przykładów",
      liveLabel: "Aktualizuj na bieżąco podczas pisania",
      runBtn: "Normalizuj",
      loadingBtn: "Ładowanie…",
      busyBtn: "Przetwarzanie…",
      stageEngine: "Silnik WASM SIMD",
      stageModel: "Model ONNX PL (~53 MB)",
      stageInit: "Inicjalizacja sesji",
      stageWait: "oczekiwanie",
      stageCached: "z pamięci podręcznej",
      stageDone: "gotowe",
      stageStart: "uruchamianie…",
      mbUnit: "MB",
      threadsUnit: "wąt.",
      readyStatus: (ver, th) => `Gotowy do pracy offline w przeglądarce (PL ${ver}, WASM SIMD, ${th} wąt.).`,
      switchingStatus: "Ładowanie modelu dla wybranego języka…",
      resultHead: "Wynik (znormalizowane spany podświetlone; najedź, aby zobaczyć oryginał i gramatykę)",
      reportBtn: "Zgłoś błąd",
      copyBtn: "Kopiuj",
      copiedBtn: "Skopiowano",
      copyFailBtn: "Błąd",
      reportTitle: "Zgłoś błąd normalizacji",
      reportHint: "Wybierz błędny span (opcjonalnie) lub wpisz poprawną formę.",
      reportPlaceholder: "Jak powinno się to czytać lub komentarz (opcjonalnie)",
      reportFootInit: "Otworzy formularz GitHub Issue z tym przykładem (nic nie jest wysyłane automatycznie).",
      reportFootSent: "Otwarto formularz GitHub Issue w nowej karcie.",
      reportSend: "Wyślij",
      mTime: "Czas inferencji",
      mSpans: "Znalezione spany",
      mChars: "Znaków",
      mRuntime: "Środowisko",
      msUnit: "ms",
      sUnit: "s",
      detailsSummary: "Analiza 3 części sieci (Part 1 Klasa → Part 2 Forma/Przypadek → Part 3 Werbalizacja)",
      emptySpans: "Nie wykryto spanów do normalizacji — tekst pozostał w 100% bez zmian.",
      thRaw: "Surowy span",
      thCls: "Part 1 · Klasa",
      thMorph: "Part 2 · Forma i przypadek",
      thNorm: "Part 3 · Werbalizacja",
      factParams: "13 125 350",
      factParamsDesc: "parametrów (Part 1: 6L enkoder+CRF · Part 2: morfologia · Part 3: 6L KV-dekoder)",
      factSize: "53 MB",
      factSizeDesc: "pełny FP32 ONNX (3 grafy z KV-cache) w cache przeglądarki, 0 reguł",
      factBench: "92.5% / 98.3%",
      factBenchDesc: "gold_eval (400, 0.35% CER) / dokładność merytoryczna benchmark_pl_v1 (0% FPR)",
      footer1:
        "Pierwsze uruchomienie pobiera silnik WASM i model FP32 ONNX (~53 MB na język) do pamięci podręcznej przeglądarki; kolejne wizyty i przełączenia języka działają błyskawicznie offline.",
      footer2Html:
        'Zwykłe słowa nie przechodzą przez generator i pozostają gwarantowanie niezmienione (FPR 0.00%). Otwarte zasoby PL: <a href="https://huggingface.co/skypro1111/lilnormalizer-pl" target="_blank" rel="noopener">Model (HF)</a> · <a href="https://huggingface.co/datasets/skypro1111/lilnormalizer-pl-dataset" target="_blank" rel="noopener">Dataset (HF)</a> · <a href="https://github.com/skypro1111/lilnormalizer-pl" target="_blank" rel="noopener">Kod (GitHub)</a> · UK: <a href="https://huggingface.co/skypro1111/lilnormalizer-uk" target="_blank" rel="noopener">lilnormalizer-uk</a>.',
    },
    examples: [
      {
        id: "sched",
        label: "Daty, godziny i grafiki",
        items: [
          {
            title: "Grafik biblioteki i skróty",
            text: "Biblioteka czynna pon.–śr. 9:00–17:00, czw. 9:00–19:00, sob. 10:00–14:00, nd. nieczynne, pok. 112.",
          },
          {
            title: "Zakresy miesięcy i godzin",
            text: "Budowa potrwa 120–150 dni, planowany termin: maj–wrzes., a recepcja działa od 8 do 20 codziennie.",
          },
          {
            title: "Historia i lata",
            text: "W 1900 r. Polska wciąż znajdowała się pod zaborami, a między rokiem 2000 a 2004 pułk dwukrotnie zmieniał garnizon.",
          },
          {
            title: "Godziny w narzędniku",
            text: "Między 9:42 a 10:01 uczniowie jedzą w stołówce drugie śniadanie, a kustoszka oprowadza o 11 grupę turystów.",
          },
        ],
      },
      {
        id: "legal_fin",
        label: "Finanse, prawo i urzędy",
        items: [
          {
            title: "Faktura VAT i sp. z o.o.",
            text: "Firma Delta sp. z o.o. wystawiła fakturę VAT na kwotę 24 850,00 zł brutto z terminem 14 dni.",
          },
          {
            title: "Kodeksy, ustępy i punkty",
            text: "Odszkodowanie wg art. 415 k.c. oraz ust. 2 pkt 3 lit. b Dz. U. z 2024 r. poz. 118 przysługuje poszkodowanemu.",
          },
          {
            title: "Kwoty w miejscowniku i %",
            text: "W reportażu wspomniano o 64 218,90 zł zaległych honorariów, a rentowność obligacji sięgnęła +4,12% w piątek.",
          },
          {
            title: "Wielkie liczby w przypadkach",
            text: "Psychologowie opiekują się 12 000 uczniów, szpital dysponuje 1 000 000 strzykawek, a redakcja podziękowała 118 tys. czytelników.",
          },
        ],
      },
      {
        id: "tech_med",
        label: "Energia, nauka i medycyna",
        items: [
          {
            title: "Fotowoltaika kWp i kWh",
            text: "Instalacja o mocy 5,0 kWp wygenerowała wczoraj 22,0 kWh energii, a na dachu zamontowano panele 12,0 kWp.",
          },
          {
            title: "Algebra, potęgi i pH",
            text: "Równanie 7x + 3 = 24 ma jedno rozwiązanie, x² − 5x + 6 ≥ 0 dwa pierwiastki, a pH gleby wyniosło 6,8 przy −3,5 °C.",
          },
          {
            title: "Ciśnienie, chemia i smog",
            text: "Przy ciśnieniu 145/95 mmHg i tętno 72/min zalecono kontrolę; stężenie CO₂ wzrosło, a PM2.5 wyniosło 48,0 µg/m³.",
          },
          {
            title: "Motoryzacja i przepisy",
            text: "Dzięki 4-cylindrowemu silnikowi auto spala 5,8 l/100 km przy 120 km/h. Wsyp ¾ kg mąki i dodaj ⅓ szklanki mleka.",
          },
        ],
      },
      {
        id: "addr_dev",
        label: "Adresy, IT i URL",
        items: [
          {
            title: "Przeprowadzka i kody pocztowe",
            text: "Makler przeniósł biuro z ul. Złotej 17 na al. Niepodległości 63/4, a paczkę wysłano na os. Piastów 22C/15, 31-154 Kraków.",
          },
          {
            title: "Firmware, Zoom i Teams",
            text: "Zaktualizuj firmware do v4.0.2 przez OTA, nie przez USB. Rozdzielczość 1080p wystarczy na Zoomie i w Teamsach.",
          },
          {
            title: "GitHub, e-mail i telefon",
            text: "Kod znajdziesz na https://github.com/skypro1111/lilnormalizer-pl, pytania pisz na kontakt@firma.pl lub dzwoń pod nr tel. 22 617 40 85.",
          },
          {
            title: "Drogi, pociągi i GPS",
            text: "Pociąg EIP odjeżdża z peronu 4, a wypadek zdarzył się na 52°24'N 16°55'E przy zjeździe z A1 na DK44.",
          },
        ],
      },
      {
        id: "morph",
        label: "Odmiana i język potoczny",
        items: [
          {
            title: "Męskoosobowe i żeńskie",
            text: "Zaprosili 4 profesorów na konferencję, a trenerka wróciła z mistrzostw z 2 medalistkami i 102 piłkami.",
          },
          {
            title: "Liczebniki zbiorowe",
            text: "Spakował 2 spodni i 3 par okularów, na wsi nakarmił 5 cieląt, a muzycy grali na 4 skrzypiec.",
          },
          {
            title: "Social media i wydłużenia",
            text: "Super wiadomośććć 😍😍! Wynik testu wyszedł 85/100 — nieźleee! Przyszło właśnie 5 MMS-ów.",
          },
          {
            title: "Tytuły i numery",
            text: "Kustosz podziękował prof. Zielińskiemu za obraz opatrzony nr 372, a dr Anna Nowak wydała decyzję.",
          },
        ],
      },
      {
        id: "clean",
        label: "Czysty tekst",
        items: [
          {
            title: "Proza literacka (0 spanów)",
            text: "Nad Wisłą zapadał ciepły letni wieczór, lekki wiatr kołysał koronami drzew, a na bulwarach powoli cichły rozmowy spacerowiczów.",
          },
          {
            title: "Akapit prasowy (0 spanów)",
            text: "Polscy inżynierowie opracowali kompaktową sieć neuronową do przygotowania tekstów przed syntezą mowy, działającą całkowicie lokalnie w przeglądarce.",
          },
        ],
      },
    ],
  },

  uk: {
    code: "uk",
    flag: "🇺🇦",
    name: "Українська",
    htmlLang: "uk",
    modelRepo: "skypro1111/lilnormalizer-uk",
    datasetRepo: "skypro1111/lilnormalizer-uk-dataset",
    githubRepo: "skypro1111/lilnormalizer-uk",
    onnxBaseUrl: "https://huggingface.co/skypro1111/lilnormalizer-uk/resolve/main/onnx",
    rootConfigUrl: "https://huggingface.co/skypro1111/lilnormalizer-uk/resolve/main/config.json",
    defaultVersion: "v10",
    defaultText:
      "У 2020–2025 рр. до 350-річчя міста збудували 3-поверховий корпус: тариф 6,85 грн/кВт·год, напруга 220 В / 50 Гц, репозиторій https://github.com/lang-uk/ukrainian-tts-preprocessing.",
    ui: {
      pageTitle: "Український нормалізатор тексту — у браузері",
      h1Main: "Нормалізатор тексту TTS",
      h1Sub: "у браузері",
      introHtml:
        "Чисто нейромережева вербалізація чисел, дат, одиниць, валют, URL, абревіатур та англіцизмів із контекстним відмінюванням перед TTS — без регулярних виразів і препроцесингу. <strong>Модель працює просто у вашому браузері: текст нікуди не надсилається.</strong>",
      langLabel: "Мова моделі",
      inputAria: "Український текст для нормалізації",
      placeholder: "Введіть сирий текст (числа, дати, URL, одиниці, абревіатури…) або оберіть приклад нижче…",
      hotkeyHtml: "Натисніть <code>Ctrl</code>+<code>Enter</code> (або <code>⌘</code>+<code>Enter</code>), щоб нормалізувати.",
      clearBtn: "Очистити",
      catLabel: "Категорія прикладів",
      liveLabel: "Оновлювати на льоту під час вводу",
      runBtn: "Нормалізувати",
      loadingBtn: "Завантаження…",
      busyBtn: "Обробка…",
      stageEngine: "WASM SIMD рушій",
      stageModel: "ONNX модель UK (~52 МБ)",
      stageInit: "Ініціалізація сесій",
      stageWait: "очікування",
      stageCached: "з кешу",
      stageDone: "готово",
      stageStart: "запуск…",
      mbUnit: "МБ",
      threadsUnit: "пот.",
      readyStatus: (ver, th) => `Готово до роботи офлайн у браузері (UK ${ver}, WASM SIMD, ${th} пот.).`,
      switchingStatus: "Завантаження моделі обраної мови…",
      resultHead: "Результат (нормалізовані спани підсвічені; наведення показує оригінал і граматику)",
      reportBtn: "Повідомити про помилку",
      copyBtn: "Копіювати",
      copiedBtn: "Скопійовано",
      copyFailBtn: "Не вдалося",
      reportTitle: "Повідомити про помилку нормалізації",
      reportHint: "Оберіть проблемний спан (необов’язково) або напишіть правильний варіант.",
      reportPlaceholder: "Як має читатися правильно або коментар (необов’язково)",
      reportFootInit: "Відкриється форма GitHub Issue із цим прикладом (нічого не надсилається автоматично).",
      reportFootSent: "Відкрито форму GitHub Issue у новій вкладці.",
      reportSend: "Надіслати",
      mTime: "Час інференсу",
      mSpans: "Знайдено спанів",
      mChars: "Символів",
      mRuntime: "Виконання",
      msUnit: "мс",
      sUnit: "с",
      detailsSummary: "Розбір по 3 частинах мережі (Part 1 Клас → Part 2 Форма/Відмінок → Part 3 Вербалізація)",
      emptySpans: "Спанів для нормалізації не виявлено — текст залишився 100% без змін.",
      thRaw: "Сирий спан",
      thCls: "Part 1 · Клас",
      thMorph: "Part 2 · Форма і відмінок",
      thNorm: "Part 3 · Вербалізація",
      factParams: "12 693 734",
      factParamsDesc: "параметрів (Part 1: 6L енкодер+CRF · Part 2: морфологія · Part 3: 6L KV-декодер)",
      factSize: "52 МБ",
      factSizeDesc: "повна FP32 ONNX (3 графи з KV-кешем) у кеші браузера, 0 правил",
      factBench: "93.4% / 90.3%",
      factBenchDesc: "доменний / англ. бенчмарки (обганяє Gemma3-270M у 21× меншому розмірі, 0% FPR)",
      footer1:
        "Перший запуск завантажує WASM-рушій та FP32 ONNX модель (~52 МБ на мову) і зберігає їх у кеші браузера; наступні візити й перемикання мов працюють миттєво офлайн.",
      footer2Html:
        'Звичайні слова не проходять крізь генератор і гарантовано лишаються без змін (FPR 0.00%). Відкриті ресурси UK: <a href="https://huggingface.co/skypro1111/lilnormalizer-uk" target="_blank" rel="noopener">Модель (HF)</a> · <a href="https://huggingface.co/datasets/skypro1111/lilnormalizer-uk-dataset" target="_blank" rel="noopener">Датасет (HF)</a> · <a href="https://github.com/skypro1111/lilnormalizer-uk" target="_blank" rel="noopener">Код (GitHub)</a> · PL: <a href="https://huggingface.co/skypro1111/lilnormalizer-pl" target="_blank" rel="noopener">lilnormalizer-pl</a> · <a href="https://normalize.skravchenko.dev/" target="_blank" rel="noopener">normalize.skravchenko.dev</a>.',
    },
    examples: [
      {
        id: "dev",
        label: "URL і DevOps",
        items: [
          {
            title: "GitHub URL + slug",
            text: "Репозиторій https://github.com/lang-uk/ukrainian-tts-preprocessing та https://github.com/skypro1111/liltts оновили сьогодні.",
          },
          {
            title: "API + порт + query",
            text: "Сервіс http://localhost:8080/api/v2/health?timeout=30&retry=3 піднятий на 10.0.1.42:8095 у підмережі 192.168.0.1/24.",
          },
          {
            title: "Docker і стек AI",
            text: "Образ docker.io/library/postgres:16.4-alpine працює разом із PyTorch, HuggingFace, kubectl, nginx, PostgreSQL та GraphQL.",
          },
          {
            title: "Залізо і параметри",
            text: "Модель 12,7M параметрів працює на 64 ГБ DDR5-6000 і 2 ТБ NVMe SSD з latency < 15 ms.",
          },
        ],
      },
      {
        id: "news",
        label: "Новини й фінанси",
        items: [
          {
            title: "МВФ і тарифи",
            text: "Рада виконавчих директорів МВФ завершила перегляд програми, що відкриває можливість отримати близько 690 млн доларів, а угода USMCA лишається чинною.",
          },
          {
            title: "Зведення й відмінки",
            text: "Повідомляють про рух 3 груп БпЛА біля Житомира. Чергують 2 бригади, а 3 бригада — у резерві.",
          },
          {
            title: "Ринки, акції, FX",
            text: "Акції AAPL +2,35%, курс BTC $98 450, USD/UAH 41,92, EUR/USD 1,0845, а показник WACC для галузі лишається високим.",
          },
          {
            title: "Право і документи",
            text: "Згідно з ч. 2 ст. 191 КК України та Законом №3817-IX, компанія з ЄДРПОУ 32541890 сплатила 100 000 PLN.",
          },
        ],
      },
      {
        id: "tech",
        label: "Техніка, авто, медицина",
        items: [
          {
            title: "Електрика й аудіо",
            text: "Напруга в мережі 220 В / 50 Гц, опір 47 Ом, аудіотракт 48 кГц / 24 біт із гучністю -14 LUFS.",
          },
          {
            title: "Медицина і хімія",
            text: "АТ 135/85 мм рт. ст., ЧСС 68 уд/хв, розчин H₂SO₄ 10% і NaCl 0,9%, амоксицилін 500 мг по 1 капс. 3 р/добу.",
          },
          {
            title: "Комуналка й нерухомість",
            text: "Тариф 6,85 грн/кВт·год, площа 3-кімн. квартири 86,4/52,1/14,8 м², ціна $1 678/м², об'єм 38,88 м³.",
          },
          {
            title: "Дроби й кулінарія",
            text: "Купили 2 1/4 кг борошна та 1 3/4 л молока, а розміри коробки 40×30×20 см.",
          },
        ],
      },
      {
        id: "dates",
        label: "Дати, час, адреси",
        items: [
          {
            title: "Роки й складні прикметники",
            text: "У 2020–2025 рр. до 350-річчя міста збудували 3-поверховий корпус і надали 25-відсоткову знижку для 2-річної дитини.",
          },
          {
            title: "Графік, телефон, USSD",
            text: "Графік роботи: пн–пт 08:30–19:00, сб 10:00–15:00, тел. (044) 234-56-78, перевірка балансу *111#.",
          },
          {
            title: "Адреса, пошта, історія",
            text: "01001, м. Київ, вул. С. Бандери, а/с 15; детальніше на с. 48–52 підручника про IV ст. до н. е.",
          },
        ],
      },
      {
        id: "morph",
        label: "Відмінки й жива мова",
        items: [
          {
            title: "Парні предмети (pluralia tantum)",
            text: "У майстерню замовили 2 ножиць, 3 окулярів і 4 дверей, а опитування охопило 5 мешканців.",
          },
          {
            title: "ІТ-сленг і суржик",
            text: "Ну, мій deadline змістився на 24 години, бо вилізло 13500 нових bugs, хоча стартап залучив 1500000 доларів у round A.",
          },
          {
            title: "Соцмережі та пошта",
            text: "Підписуйся на YouTube, Telegram, Threads, Instagram, LinkedIn або пиши на ivan.petrenko+work@mail.gov.ua.",
          },
        ],
      },
      {
        id: "clean",
        label: "Чистий текст",
        items: [
          {
            title: "Художня проза (0 спанів)",
            text: "Над Дніпром спускався теплий вечір, вітер ледь колисав верхівки тополь, а на березі тихо хлюпотіла вода.",
          },
          {
            title: "Новинний абзац (0 спанів)",
            text: "Українські інженери представили компактну нейромережу для підготовки текстів до озвучення, яка працює безпосередньо у браузері без жодних серверних запитів.",
          },
        ],
      },
    ],
  },
};
