# -*- coding: utf-8 -*-
"""Generate codex/ui_strings.json: every frontend UI string in 13 languages.

Language order (must match main.py LANGS):
en, fr, zh, ja, ko, zh_TW, ru, pl, es, pt, de, tr, it

The emitted file has:
  - "strings": { key: {lang: text} }      -> used as rawData.ui.<key>
  - "sections": { lang: [ ...ResourcesPanel sections... ] }
"""
import json
from pathlib import Path

LANGS = ['en', 'fr', 'zh', 'ja', 'ko', 'zh_TW', 'ru', 'pl', 'es', 'pt', 'de', 'tr', 'it']

def T(*vals):
    """Build {lang: text} from a 13-tuple in LANGS order."""
    assert len(vals) == len(LANGS), f"expected {len(LANGS)} langs, got {len(vals)}"
    return {lang: v for lang, v in zip(LANGS, vals)}

# ---------------------------------------------------------------------------
# Flat UI strings (the `S` const + a few inline strings)
# ---------------------------------------------------------------------------
strings = {
    # tabs / top-level
    "weapons":            T("Weapons", "Armes", "武器", "武器", "무기", "武器", "Оружие", "Bronie", "Armas", "Armas", "Waffen", "Silahlar", "Armi"),
    "items":              T("Items", "Objets", "道具", "アイテム", "아이템", "道具", "Предметы", "Przedmioty", "Objetos", "Itens", "Gegenstände", "Eşyalar", "Oggetti"),
    "characters":         T("Characters", "Personnages", "角色", "キャラクター", "캐릭터", "角色", "Персонажи", "Postacie", "Personajes", "Personagens", "Charaktere", "Karakterler", "Personaggi"),
    "resources":          T("Resources", "Ressources", "资源", "リソース", "자원", "資源", "Ресурсы", "Zasoby", "Recursos", "Recursos", "Ressourcen", "Kaynaklar", "Risorse"),
    # filters
    "search":             T("Search...", "Rechercher...", "搜索...", "検索...", "검색...", "搜尋...", "Поиск...", "Szukaj...", "Buscar...", "Pesquisar...", "Suchen...", "Ara...", "Cerca..."),
    "all":                T("All", "Tous", "全部", "すべて", "전체", "全部", "Все", "Wszystkie", "Todos", "Todos", "Alle", "Tüm", "Tutti"),
    "tier":               T("Rarity", "Rareté", "稀有度", "レアリティ", "희귀도", "稀有度", "Редкость", "Rzadkość", "Rareza", "Raridade", "Seltenheit", "Nadirlik", "Rarità"),
    "type":               T("Type", "Type", "类型", "タイプ", "유형", "類型", "Тип", "Typ", "Tipo", "Tipo", "Typ", "Tür", "Tipo"),
    "melee":              T("Melee", "Mêlée", "近战", "近接", "근접", "近戰", "Ближний бой", "Walka wręcz", "Cuerpo a cuerpo", "Corpo a corpo", "Nahkampf", "Yakın dövüş", "Mischia"),
    "ranged":             T("Ranged", "À distance", "远战", "遠隔", "원거리", "遠戰", "Дальний бой", "Dystans", "A distancia", "À distância", "Fernkampf", "Menzilli", "A distanza"),
    "set":                T("Set", "Catégorie", "武器类别", "種類", "분류", "類別", "Класс", "Klasa", "Clase", "Classe", "Klasse", "Sınıf", "Classe"),
    "source":             T("Source", "Source", "来源", "入手先", "출처", "來源", "Источник", "Źródło", "Origen", "Origem", "Quelle", "Kaynak", "Fonte"),
    "base":               T("Base", "Base", "本体", "ベース", "기본", "本體", "База", "Podstawa", "Base", "Base", "Basis", "Temel", "Base"),
    "baseGame":           T("Base Game", "Jeu de base", "本体", "基本ゲーム", "기본 게임", "本體", "Основная игра", "Gra podstawowa", "Juego base", "Jogo base", "Basisspiel", "Temel Oyun", "Gioco base"),
    "tag":                T("Tag", "Étiquette", "道具标签", "タグ", "태그", "標籤", "Тег", "Tag", "Etiqueta", "Etiqueta", "Tag", "Etiket", "Etichetta"),
    "sort":               T("Sort", "Trier", "排序", "並び替え", "정렬", "排序", "Сортировка", "Sortuj", "Ordenar", "Ordenar", "Sortieren", "Sırala", "Ordina"),
    "default":            T("Default", "Par défaut", "默认", "デフォルト", "기본", "預設", "По умолчанию", "Domyślnie", "Predeterminado", "Padrão", "Standard", "Varsayılan", "Predefinito"),
    "price":              T("Price", "Prix", "价格", "価格", "가격", "價格", "Цена", "Cena", "Precio", "Preço", "Preis", "Fiyat", "Prezzo"),
    "showPrice":          T("Show Price", "Afficher le prix", "显示价格", "価格を表示", "가격 표시", "顯示價格", "Показать цену", "Pokaż cenę", "Mostrar precio", "Mostrar preço", "Preis anzeigen", "Fiyatı göster", "Mostra prezzo"),
    "badges":             T("Badges", "Badges", "角标", "バッジ", "배지", "角標", "Значки", "Odznaki", "Insignias", "Selos", "Abzeichen", "Rozetler", "Badge"),
    "noMutCopy":          T("Mutation can't copy", "Non copiable par Mutation", "异变无法复制", "変異でコピー不可", "돌연변이 복제 불가", "異變無法複製", "Мутация не копирует", "Mutacja nie kopiuje", "Mutación no copia", "Mutação não copia", "Mutation kopiert nicht", "Mutasyon kopyalayamaz", "Mutazione non copia"),
    "noMutRemove":        T("Mutation can't remove", "Non retirable par Mutation", "异变无法清除", "変異で除去不可", "돌연변이 제거 불가", "異變無法清除", "Мутация не убирает", "Mutacja nie usuwa", "Mutación no elimina", "Mutação não remove", "Mutation entfernt nicht", "Mutasyon kaldıramaz", "Mutazione non rimuove"),
    "mutation":           T("Mutation", "Mutation", "异变", "変異", "돌연변이", "異變", "Мутация", "Mutacja", "Mutación", "Mutação", "Mutation", "Mutasyon", "Mutazione"),
    "mutLimit":           T("Mutation Limit", "Limite de mutation", "异变限制", "変異制限", "돌연변이 제한", "異變限制", "Ограничение мутации", "Limit mutacji", "Límite de mutación", "Limite de mutação", "Mutationslimit", "Mutasyon sınırı", "Limite di mutazione"),
    "mutNoCopy":          T("Can't Be Copied", "Non copiable", "无法复制", "コピー不可", "복제 불가", "無法複製", "Нельзя скопировать", "Nie do skopiowania", "No copiable", "Não copiável", "Nicht kopierbar", "Kopyalanamaz", "Non copiabile"),
    "mutCapped":          T("Copy Capped", "Copie plafonnée", "复制有上限", "コピー上限あり", "복제 상한 있음", "複製有上限", "Копирование ограничено", "Kopiowanie z limitem", "Copia con tope", "Cópia com limite", "Kopie begrenzt", "Kopyalama sınırlı", "Copia limitata"),
    "mutNoCopyDesc":      T("Mutation can't copy this item's core effects", "La mutation ne peut pas copier les effets principaux de cet objet", "异变无法复制此道具核心效果", "変異はこのアイテムの主要効果をコピーできない", "돌연변이는 이 아이템의 핵심 효과를 복제할 수 없음", "異變無法複製此道具核心效果", "Мутация не может скопировать основные эффекты этого предмета", "Mutacja nie może skopiować głównych efektów tego przedmiotu", "La mutación no puede copiar los efectos principales de este objeto", "A mutação não pode copiar os efeitos principais deste item", "Mutation kann die Haupteffekte dieses Gegenstands nicht kopieren", "Mutasyon bu eşyanın temel etkilerini kopyalayamaz", "La mutazione non può copiare gli effetti principali di questo oggetto"),
    "mutMinEvoDesc":      T("Every copyable effect needs |Mutation| ≥ {0}", "Chaque effet copiable requiert |Mutation| ≥ {0}", "所有可复制效果都需要 |异变| ≥ {0}", "コピー可能な効果はすべて |変異| ≥ {0} が必要", "복제 가능한 모든 효과는 |돌연변이| ≥ {0} 필요", "所有可複製效果都需要 |異變| ≥ {0}", "Каждый копируемый эффект требует |Мутация| ≥ {0}", "Każdy kopiowalny efekt wymaga |Mutacja| ≥ {0}", "Cada efecto copiable requiere |Mutación| ≥ {0}", "Cada efeito copiável requer |Mutação| ≥ {0}", "Jeder kopierbare Effekt benötigt |Mutation| ≥ {0}", "Kopyalanabilir her etki |Mutasyon| ≥ {0} gerektirir", "Ogni effetto copiabile richiede |Mutazione| ≥ {0}"),
    "mutCappedDesc":      T("No longer copied once the chance / stat / count reaches its cap", "N'est plus copié une fois la chance / stat / quantité au plafond", "概率 / 属性 / 数量达到上限后不再被复制", "確率 / ステータス / 数が上限に達するとコピーされなくなる", "확률 / 능력치 / 개수가 상한에 도달하면 더 이상 복제되지 않음", "機率 / 屬性 / 數量達到上限後不再被複製", "Больше не копируется, когда шанс / стат / количество достигает предела", "Nie jest już kopiowany, gdy szansa / statystyka / liczba osiągnie limit", "Deja de copiarse cuando la probabilidad / estadística / cantidad llega al tope", "Deixa de ser copiado quando a chance / atributo / quantidade atinge o limite", "Wird nicht mehr kopiert, sobald Chance / Wert / Anzahl die Grenze erreicht", "Şans / stat / sayı sınıra ulaşınca artık kopyalanmaz", "Non viene più copiato quando probabilità / statistica / quantità raggiunge il limite"),
    "mutNeed":          T("Needs Mutation ≥ {0}", "Mutation ≥ {0} requise", "需异变≥{0}", "変異≥{0}が必要", "돌연변이 ≥ {0} 필요", "需異變≥{0}", "Нужна Мутация ≥ {0}", "Wymaga Mutacji ≥ {0}", "Requiere Mutación ≥ {0}", "Requer Mutação ≥ {0}", "Benötigt Mutation ≥ {0}", "Mutasyon ≥ {0} gerekir", "Richiede Mutazione ≥ {0}"),
    "on":                 T("On", "Activé", "开", "オン", "켜기", "開", "Вкл", "Wł.", "Activado", "Ligado", "An", "Açık", "Attivo"),
    "off":                T("Off", "Désactivé", "关", "オフ", "끄기", "關", "Выкл", "Wył.", "Desactivado", "Desligado", "Aus", "Kapalı", "Disattivo"),
    # sort options
    "sortDamage":         T("Damage", "Dégâts", "伤害", "ダメージ", "대미지", "傷害", "Урон", "Obrażenia", "Daño", "Dano", "Schaden", "Hasar", "Danni"),
    "sortCrit":           T("Crit", "Crit", "暴击", "クリティカル", "치명타", "暴擊", "Крит", "Crit", "Crít", "Crít", "Crit", "Eleştiri", "Crit"),
    "sortCooldown":       T("Cooldown", "Récupération", "冷却", "クールダウン", "재사용 대기시간", "冷卻", "Перезарядка", "Odstęp", "Enfriamiento", "Recarga", "Abklingzeit", "Bekleme", "Ricarica"),
    "sortRange":          T("Range", "Portée", "范围", "射程", "사거리", "範圍", "Дальность", "Zasięg", "Alcance", "Alcance", "Reichweite", "Menzil", "Gittata"),
    # stat short labels
    "damage":             T("Damage", "Dégâts", "伤害", "ダメージ", "대미지", "傷害", "Урон", "Obrażenia", "Daño", "Dano", "Schaden", "Hasar", "Danni"),
    "crit":               T("Crit", "Crit", "暴击", "クリティカル", "치명타", "暴擊", "Крит", "Crit", "Crít", "Crít", "Crit", "Eleştiri", "Crit"),
    "cooldown":           T("Cooldown", "Récupération", "冷却", "クールダウン", "재사용 대기시간", "冷卻", "Перезарядка", "Odstęp", "Enfriamiento", "Recarga", "Abklingzeit", "Bekleme", "Ricarica"),
    "knockback":          T("Knockback", "Recul", "击退", "ノックバック", "넉백", "擊退", "Отбрасывание", "Odrzut", "Empuje", "Recuo", "Rückstoß", "Geri itme", "Respingimento"),
    "range":              T("Range", "Portée", "范围", "射程", "사거리", "範圍", "Дальность", "Zasięg", "Alcance", "Alcance", "Reichweite", "Menzil", "Gittata"),
    "accuracy":           T("Accuracy", "Précision", "命中率", "命中率", "명중률", "命中率", "Меткость", "Celność", "Precisión", "Precisão", "Genauigkeit", "İsabet", "Precisione"),
    "lifesteal":          T("Lifesteal", "Vol de vie", "生命窃取", "ライフスティール", "생명력 흡수", "生命竊取", "Кража жизни", "Kradzież życia", "Robo de vida", "Roubo de vida", "Lebensdiebstahl", "Can çalma", "Rubavita"),
    "piercing":           T("Piercing", "Perforation", "贯通", "貫通", "관통", "貫通", "Пробивание", "Przebijanie", "Perforación", "Perfuração", "Durchdringung", "Delme", "Perforazione"),
    "bounce":             T("Bounce", "Rebond", "反弹", "バウンス", "바운스", "反彈", "Отскок", "Odbicie", "Rebote", "Ricochete", "Abpraller", "Sekme", "Rimbalzo"),
    "projectiles":        T("Projectiles", "Projectiles", "投射物", "投射物", "투사체", "投射物", "Снаряды", "Pociski", "Proyectiles", "Projéteis", "Projektile", "Mermiler", "Proiettili"),
    "dmg":                T("dmg", "dmg", "伤害", "ダメージ", "대미지", "傷害", "урон", "obr.", "daño", "dano", "Schad", "hasar", "danni"),
    "dps":                T("DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS", "DPS"),
    "basePrice":          T("Base Price", "Prix de base", "基础价格", "基本価格", "기본 가격", "基礎價格", "Базовая цена", "Cena bazowa", "Precio base", "Preço base", "Basispreis", "Temel fiyat", "Prezzo base"),
    "perWave":            T("/wave", "/vague", "/波", "/ウェーブ", "/웨이브", "每波", "/волна", "/fala", "/ronda", "/onda", "/Welle", "/dalga", "/onda"),
    "wave":               T("Wave", "Vague", "波次", "ウェーブ", "웨이브", "波次", "Волна", "Fala", "Ronda", "Onda", "Welle", "Dalga", "Onda"),
    # detail panel
    "effects":            T("Effects", "Effets", "效果", "効果", "효과", "效果", "Эффекты", "Efekty", "Efectos", "Efeitos", "Effekte", "Etkiler", "Effetti"),
    "startingWeapons":    T("Starting Weapons", "Armes de départ", "起始武器", "初期武器", "시작 무기", "起始武器", "Стартовое оружие", "Bronie początkowe", "Armas iniciales", "Armas iniciais", "Startwaffen", "Başlangıç silahları", "Armi iniziali"),
    "bannedItems":        T("Banned Items", "Objets exclus", "禁用道具", "出現しないアイテム", "금지 아이템", "禁用道具", "Запрещённые предметы", "Zablokowane przedmioty", "Objetos excluidos", "Itens excluídos", "Gesperrte Gegenstände", "Yasaklı eşyalar", "Oggetti esclusi"),
    "preferredTags":      T("Preferred Tags", "Étiquettes préférées", "偏好标签", "推奨タグ", "선호 태그", "偏好標籤", "Предпочитаемые теги", "Preferowane tagi", "Etiquetas preferidas", "Etiquetas preferidas", "Bevorzugte Tags", "Tercih edilen etiketler", "Etichette preferite"),
    "unique":             T("Unique", "Unique", "独特", "ユニーク", "고유", "獨特", "Уникальный", "Unikalny", "Único", "Único", "Einzigartig", "Benzersiz", "Unico"),
    "limited":            T("Limited", "Limité", "限制", "制限", "제한", "限制", "Ограниченный", "Ograniczony", "Limitado", "Limitado", "Begrenzt", "Sınırlı", "Limitato"),
    "clickToSee":         T("Click to see details", "Cliquez pour voir les détails", "点击左侧查看详情", "左をクリックして詳細を表示", "왼쪽을 클릭하여 세부 정보 보기", "點擊左側查看詳細", "Нажмите, чтобы увидеть подробности", "Kliknij, aby zobaczyć szczegóły", "Haz clic para ver detalles", "Clique para ver detalhes", "Klicken Sie für Details", "Ayrıntılar için tıklayın", "Clicca per vedere i dettagli"),
    "belowNightmare":     T("Danger 5", "Danger 5", "难5", "難易度5", "위험 5", "難5", "Опасность 5", "Niebezpieczeństwo 5", "Peligro 5", "Perigo 5", "Gefahr 5", "Tehlike 5", "Pericolo 5"),
    "nightmare":          T("Nightmare", "Cauchemar", "噩梦", "ナイトメア", "나이트메어", "噩夢", "Кошмар", "Koszmar", "Pesadilla", "Pesadelo", "Albtraum", "Kâbus", "Incubo"),
    "basePriceShort":     T("Price", "Prix", "价格", "価格", "가격", "價格", "Цена", "Cena", "Precio", "Preço", "Preis", "Fiyat", "Prezzo"),
    "belowNightmareShort":T("D5", "D5", "难5", "難5", "D5", "難5", "D5", "D5", "D5", "D5", "D5", "D5", "D5"),
    "nightmareShort":     T("NM", "NM", "噩梦", "NM", "NM", "噩夢", "NM", "NM", "NM", "NM", "NM", "NM", "NM"),
    # attack speed calc
    "attackSpeedCalc":    T("Attack Speed Calculator", "Calculateur de vitesse d'attaque", "攻速计算器", "攻撃速度計算機", "공격 속도 계산기", "攻速計算機", "Калькулятор скорости атаки", "Kalkulator szybkości ataku", "Calculadora de velocidad de ataque", "Calculadora de velocidade de ataque", "Angriffsgeschwindigkeitsrechner", "Saldırı hızı hesaplayıcı", "Calcolatore velocità d'attacco"),
    "attackSpeed":        T("A.Spd", "Vit. Atq", "攻速", "攻速", "공속", "攻速", "Ск. атаки", "Szyb. atk", "Vel. Atq", "Vel. Atq", "Angr.-Tempo", "Sal. Hız", "Vel. Att"),
    "statRange":          T("Range", "Portée", "范围", "射程", "사거리", "範圍", "Дальность", "Zasięg", "Alcance", "Alcance", "Reichweite", "Menzil", "Gittata"),
    "attackSpeedBreakpoints": T("A.Spd Breakpoints", "Seuils de vit. atq", "攻速断点", "攻撃速度ブレイクポイント", "공격 속도 분기점", "攻速斷點", "Контрольные точки скорости атаки", "Punkty szybkości ataku", "Puntos de vel. atq", "Pontos de vel. atq", "Angriffsschwellen", "Saldırı hızı kırılım noktaları", "Soglie vel. att"),
    "curse":              T("Curse", "Malédiction", "诅咒", "呪い", "저주", "詛咒", "Проклятие", "Klątwa", "Maldición", "Maldição", "Fluch", "Lanet", "Maledizione"),
    "special":            T("Special", "Spécial", "特殊", "特殊", "특수", "特殊", "Особые", "Specjalne", "Especial", "Especial", "Spezial", "Özel", "Speciale"),
    "fossil":             T("Fossils", "Fossiles", "化石", "化石", "화석", "化石", "Окаменелости", "Skamieliny", "Fósiles", "Fósseis", "Fossilien", "Fosiller", "Fossili"),
    "related":            T("Related", "Contenu lié", "关联内容", "関連", "관련 항목", "關聯內容", "Связанное", "Powiązane", "Relacionado", "Relacionado", "Verwandt", "İlgili", "Correlati"),
    "mecha":              T("Mecha", "Méca", "机械化", "メカ化", "기계화", "機械化", "Механизация", "Mechanizacja", "Mecanizar", "Mecanizar", "Mecha", "Mekanik", "Meccanizza"),
    "clear":              T("Clear Filters", "Effacer les filtres", "清除筛选", "フィルターをクリア", "필터 지우기", "清除篩選", "Очистить фильтры", "Wyczyść filtry", "Borrar filtros", "Limpar filtros", "Filter löschen", "Filtreleri temizle", "Cancella filtri"),
    "weaponCount":        T("#Weapon", "#Arme", "武器数量", "武器数", "무기 수", "武器數量", "№ Оружие", "#Bronie", "#Arma", "#Arma", "#Waffe", "#Silah", "#Arma"),
    "frames":             T("Frames", "Frames", "帧数", "フレーム", "프레임", "幀數", "Кадры", "Klatki", "Fotogramas", "Quadros", "Frames", "Kareler", "Fotogrammi"),
    "tooltipCooldown":    T("Tooltip Cooldown", "Récupération (info)", "显示冷却", "ツールチップクールダウン", "툴팁 재사용", "顯示冷卻", "Перезарядка (подсказка)", "Odstęp (podpowiedź)", "Enfriamiento (información)", "Recarga (dica)", "Abklingzeit (Tooltip)", "İpucu bekleme", "Ricarica (tooltip)"),
    "actualCooldown":     T("Actual Cooldown", "Récupération (réelle)", "实际冷却", "実際のクールダウン", "실제 재사용", "實際冷卻", "Фактическая перезарядка", "Odstęp (rzeczywisty)", "Enfriamiento real", "Recarga real", "Tatsächliche Abklingzeit", "Gerçek bekleme", "Ricarica reale"),
    "tooltip":            T("Tooltip", "Info", "显示", "ツールチップ", "툴팁", "顯示", "Подсказка", "Podpowiedź", "Información", "Dica", "Tooltip", "İpucu", "Tooltip"),
    "actual":             T("Actual", "Réelle", "实际", "実際", "실제", "實際", "Фактически", "Rzeczywisty", "Real", "Real", "Tatsächlich", "Gerçek", "Reale"),
    "rangeInfo":          T(
        "Player range stat. Actual bonus is halved (e.g. 150 base range + 100 range stat → 200 weapon range)",
        "La statistique de portée du joueur. Le bonus réel est divisé par deux (ex. 150 portée de base + 100 en portée → 200 portée d'arme)",
        "玩家范围属性。实际加成减半（例如，150基础范围 + 100范围属性 → 200武器范围）",
        "プレイヤーの射程ステータス。実際のボーナスは半減します（例：基本射程150 + 射程ステータス100 → 武器射程200）",
        "플레이어 사거리 능력치. 실제 보너스는 절반으로 감소합니다 (예: 기본 사거리 150 + 사거리 능력치 100 → 무기 사거리 200)",
        "玩家範圍屬性。實際加成減半（例如，150基礎範圍 + 100範圍屬性 → 200武器範圍）",
        "Характеристика дальности игрока. Фактический бонус уменьшается вдвое (напр. базовая дальность 150 + 100 дальности → дальность оружия 200)",
        "Statystyka zasięgu gracza. Faktyczna premia jest o połowę mniejsza (np. 150 bazowego zasięgu + 100 ze statystyki → 200 zasięgu broni)",
        "Estadística de alcance del jugador. La bonificación real se reduce a la mitad (p. ej. 150 alcance base + 100 de alcance → 200 alcance de arma)",
        "Estatística de alcance do jogador. O bônus real é reduzido pela metade (ex. 150 alcance base + 100 de alcance → 200 alcance da arma)",
        "Reichweitenwert des Spielers. Der tatsächliche Bonus halbiert sich (z. B. 150 Basisreichweite + 100 Reichweite → 200 Waffenreichweite)",
        "Oyuncu menzil değeri. Gerçek bonus yarıya düşer (ör. 150 taban menzil + 100 menzil → 200 silah menzili)",
        "Statistica di gittata del giocatore. Il bonus effettivo è dimezzato (es. 150 gittata base + 100 gittata → 200 gittata arma)",
    ),
    # ResourcesPanel inline strings
    "about":              T("About", "À propos", "关于", "について", "정보", "關於", "О нас", "O nas", "Acerca de", "Sobre", "Über", "Hakkında", "Informazioni"),
    "aboutText":          T(
        "If you find this helpful, please consider giving me a star on GitHub! Thank you!",
        "Si cela vous aide, n'hésitez pas à me mettre une étoile sur GitHub ! Merci !",
        "如果你觉得这个有帮助，请考虑在 GitHub 上给我点个 star！谢谢！",
        "役に立ったと思ったら、GitHubでスターをいただけると嬉しいです！ありがとうございます！",
        "도움이 되셨다면 GitHub에 별을 눌러주세요! 감사합니다!",
        "如果你覺得這個有幫助，請考慮在 GitHub 上給我點個 star！謝謝！",
        "Если вам помогло, поставьте мне звезду на GitHub! Спасибо!",
        "Jeśli to pomaga, rozważ zostawienie gwiazdki na GitHubie! Dziękuję!",
        "Si te resulta útil, ¡considera darme una estrella en GitHub! ¡Gracias!",
        "Se isto for útil, considere me dar uma estrela no GitHub! Obrigado!",
        "Wenn dir das hilft, gib mir gerne einen Stern auf GitHub! Danke!",
        "Yararlı bulursanız GitHub'da yıldız vermeyi düşünün! Teşekkürler!",
        "Se ti è utile, considera di mettermi una stella su GitHub! Grazie!",
    ),
    "tryMods":            T("Try out my Brotato mods:", "Essayez mes mods Brotato :", "试试我的 Brotato 模组：", "私のBrotatoMODを試してみてください：", "제 Brotato 모드를 사용해 보세요:", "試試我的 Brotato 模組：", "Попробуйте мои моды Brotato:", "Wypróbuj moje mody do Brotato:", "Prueba mis mods de Brotato:", "Experimente meus mods de Brotato:", "Probier meine Brotato-Mods aus:", "Brotato modlarımı deneyin:", "Prova i miei mod di Brotato:"),
    "modCurse":           T("Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "诅咒和双面升级 / Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "詛咒和雙面升級 / Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades", "Cursed & Double Sided Upgrades"),
    "modOneItem":         T("One Item to Rule Them All v2", "One Item to Rule Them All v2", "假如所有道具变成 / One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2", "假如所有道具變成 / One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2", "One Item to Rule Them All v2"),
    "modAutoAnthony":     T("Auto-Anthonyology", "Auto-Anthonyology", "东尼算法 / Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology", "東尼算法 / Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology", "Auto-Anthonyology"),
    "modBroEditor":       T("BroEditor", "BroEditor", "万能可视化编辑器 / BroEditor", "BroEditor", "BroEditor", "万能可视化编辑器 / BroEditor", "BroEditor", "BroEditor", "BroEditor", "BroEditor", "BroEditor", "BroEditor", "BroEditor"),
    # cooldown / reload calculator strings
    "reload":             T("Reload", "Rechargement", "换弹", "リロード", "재장전", "換彈", "Смена магазина", "Przeładowanie", "Recarga", "Recarregamento", "Nachladen", "Yeniden doldurma", "Ricaricamento"),
    "cooldownIs":         T("", "", "每发射{shots}次", "{shots}回毎", "{shots}회마다", "每發射{shots}次", "", "", "", "", "", "", ""),
    # cooldownEvery is the TRAILING "every N shots" phrase. For languages whose
    # cooldownIs already embeds {shots} at the front (zh/ja/ko/zh_TW) this is empty.
    "cooldownEvery":      T(" every {shots} shots", " toutes les {shots} attaques", "", "", "", "", " каждые {shots} выстрелов", " co {shots} strzałów", " cada {shots} disparos", " a cada {shots} tiros", " alle {shots} Schüsse", " her {shots} atışta", " ogni {shots} colpi"),
    "everyShotsColon":    T("every {shots} shots:", "toutes les {shots} attaques :", "每发射{shots}次:", "リロード毎{shots}回:", "장전 {shots}회마다:", "每發射{shots}次:", "каждые {shots} выстрелов:", "co {shots} strzałów:", "cada {shots} disparos:", "a cada {shots} tiros:", "alle {shots} Schüsse:", "her {shots} atışta:", "ogni {shots} colpi:"),
    "equiv":              T("equiv", "équiv", "等效", "相当", "상당", "等效", "экв", "odpow", "equiv", "equiv", "äquiv", "eşdeğ", "equiv"),
    "attackThrust":       T("(Thrust)", "(Estoc)", "(突刺)", "(突き)", "(찌르기)", "(突刺)", "(Выпад)", "(Pchnięcie)", "(Embestida)", "(Estocada)", "(Stich)", "(Saplama)", "(Spinta)"),
    "attackSweep":        T("(Sweep)", "(Fauchage)", "(横扫)", "(薙ぎ)", "(휩쓸기)", "(橫掃)", "(Размаx)", "(Zamiatanie)", "(Barrido)", "(Varredura)", "(Schwung)", "(Süpürme)", "(Falcio)"),
    # update history
    "history":            T("Update History", "Historique des mises à jour", "更新历史", "アップデート履歴", "업데이트 기록", "更新歷史", "История обновлений", "Historia aktualizacji", "Historial de actualizaciones", "Histórico de atualizações", "Update-Verlauf", "Güncelleme geçmişi", "Cronologia aggiornamenti"),
    "mechHistory":        T("Mechanics Update History", "Historique des mécaniques", "机制更新历史", "システム更新履歴", "시스템 업데이트 기록", "機制更新歷史", "История изменений механик", "Historia zmian mechanik", "Historial de mecánicas", "Histórico de mecânicas", "Verlauf der Spielmechaniken", "Mekanik güncelleme geçmişi", "Cronologia meccaniche"),
    "mechHistoryDesc": T("Mechanics changes to the shop, mutation and mechanization since 1.2.0.0", "Changements mécaniques de la boutique, de la mutation et de la mécanisation depuis 1.2.0.0", "1.2.0.0 以来商店、异变与机械化的机制调整", "1.2.0.0以降のショップ・変異・メカ化の仕様変更", "1.2.0.0 이후 상점·돌연변이·기계화 메커니즘 변경", "1.2.0.0 以來商店、異變與機械化的機制調整", "Механические изменения магазина, мутации и механизации с 1.2.0.0", "Zmiany mechaniki sklepu, mutacji i mechanizacji od 1.2.0.0", "Cambios de mecánica de tienda, mutación y mecanización desde 1.2.0.0", "Mudanças de mecânica da loja, mutação e mecanização desde 1.2.0.0", "Mechanikänderungen an Shop, Mutation und Mechanisierung seit 1.2.0.0", "1.2.0.0'dan beri mağaza, mutasyon ve mekanizasyon mekanik değişiklikleri", "Modifiche meccaniche a negozio, mutazione e meccanizzazione dalla 1.2.0.0"),
    "histBuff":           T("Buff", "Amélioration", "增强", "強化", "상향", "增強", "Усиление", "Wzmocnienie", "Mejora", "Melhoria", "Buff", "Güçlendirme", "Potenziamento"),
    "histNerf":           T("Nerf", "Affaiblissement", "削弱", "弱体化", "하향", "削弱", "Ослабление", "Osłabienie", "Debilitación", "Enfraquecimento", "Nerf", "Zayıflatma", "Indebolimento"),
    "histRework":         T("Rework", "Refonte", "重做", "調整", "개편", "重做", "Переработка", "Przeróbka", "Rediseño", "Reformulação", "Überarbeitung", "Yeniden düzenleme", "Rielaborazione"),
    "histFix":            T("Fix", "Correction", "修复", "修正", "수정", "修復", "Исправление", "Poprawka", "Corrección", "Correção", "Korrektur", "Düzeltme", "Correzione"),
    "histAdded":          T("New", "Nouveau", "新增", "追加", "추가", "新增", "Новое", "Nowe", "Nuevo", "Novo", "Neu", "Yeni", "Nuovo"),
    "histRemoved":        T("Removed", "Retiré", "移除", "削除", "삭제", "移除", "Удалено", "Usunięto", "Eliminado", "Removido", "Entfernt", "Kaldırıldı", "Rimosso"),
    "histNew":            T("Added to the game", "Ajouté au jeu", "加入游戏", "ゲームに追加", "게임에 추가됨", "加入遊戲", "Добавлено в игру", "Dodano do gry", "Añadido al juego", "Adicionado ao jogo", "Zum Spiel hinzugefügt", "Oyuna eklendi", "Aggiunto al gioco"),
    "histMaxNb":          T("Max owned", "Maximum possédé", "持有上限", "所持上限", "보유 한도", "持有上限", "Макс. количество", "Maks. liczba", "Máximo", "Máximo", "Max. Anzahl", "En fazla", "Massimo"),
    "histNoUpgrade":      T("No longer offered on level up", "N'est plus proposé à la montée de niveau", "升级时不再出现", "レベルアップ時に出なくなった", "레벨업 시 더 이상 등장하지 않음", "升級時不再出現", "Больше не предлагается при повышении уровня", "Nie pojawia się już przy awansie", "Ya no aparece al subir de nivel", "Não aparece mais ao subir de nível", "Wird beim Levelaufstieg nicht mehr angeboten", "Seviye atlarken artık çıkmıyor", "Non più offerto al passaggio di livello"),
    "histStartFor":       T("Now a starting weapon for", "Désormais arme de départ de", "现在可作为以下角色的初始武器", "初期武器として選べるキャラクター", "이제 다음 캐릭터의 시작 무기", "現在可作為以下角色的初始武器", "Теперь стартовое оружие для", "Teraz broń startowa dla", "Ahora es arma inicial de", "Agora é arma inicial de", "Jetzt Startwaffe für", "Artık başlangıç silahı", "Ora arma iniziale per"),
    "histTierRemoved":    T("Tier removed", "Rang retiré", "移除级别", "削除されたランク", "삭제된 등급", "移除級別", "Удалён уровень", "Usunięty poziom", "Nivel eliminado", "Nível removido", "Stufe entfernt", "Kaldırılan seviye", "Livello rimosso"),
    "histBanned":         T("No longer appears", "N'apparaît plus", "不再出现", "出現しなくなった", "더 이상 등장하지 않음", "不再出現", "Больше не появляется", "Już się nie pojawia", "Ya no aparece", "Não aparece mais", "Erscheint nicht mehr", "Artık çıkmıyor", "Non compare più"),
}

# ---------------------------------------------------------------------------
# Item tag translations (the TAG_TRANSLATIONS map in codexStore.js).
# Sourced from the game's translation CSV where a key exists
# (WEAPON_CLASS_EXPLOSIVE, KNOCKBACK, MENU_LOCK, PET, STRUCTURE, STAT_*,
# NUMBER_OF_ENEMIES, XP_GAIN); tags without a game string keep sensible
# English/Chinese defaults.
# ---------------------------------------------------------------------------
tag_translations = {
    "consumable":        T("Consumable", "Consommable", "消耗品", "消耗品", "소모품", "消耗品", "Расходуемое", "Przedmiot jednorazowy", "Consumible", "Consumível", "Verbrauchsgegenstand", "Tüketilebilir", "Consumabile"),
    "economy":           T("Economy", "Économie", "经济", "経済", "경제", "經濟", "Экономика", "Ekonomia", "Economía", "Economia", "Wirtschaft", "Ekonomi", "Economia"),
    "exploration":       T("Exploration", "Exploration", "探索", "探索", "탐험", "探索", "Исследование", "Eksploracja", "Exploración", "Exploração", "Erkundung", "Keşif", "Esplorazione"),
    "explosive":         T("Explosive", "Explosif", "爆炸", "爆発", "폭발성", "爆炸", "Разрывное", "Wybuchowa", "Explosiva", "Explosiva", "Explosiv", "Patlayıcı", "Arma esplosiva"),
    "knockback":         T("Knockback", "Poussée", "击退", "ノックバック", "넉백", "擊退", "Отталкивание", "Odrzut", "Derribo", "Empurrão", "Rückstoß", "İtme", "Respinta"),
    "less_enemies":      T("Less Enemies", "Moins d'ennemis", "减少敌人", "敵が少ない", "적 감소", "減少敵人", "Меньше врагов", "Mniej wrogów", "Menos enemigos", "Menos inimigos", "Weniger Feinde", "Daha az düşman", "Meno nemici"),
    "less_enemy_speed":  T("Less Enemy Speed", "Vitesse ennemie réduite", "减少敌人速度", "敵の速度低下", "적 속도 감소", "減少敵人速度", "Снижение скорости врагов", "Mniejsza prędkość wrogów", "Menor velocidad enemiga", "Velocidade inimiga reduzida", "Geringere Feindgeschwindigkeit", "Düşman hızı azaltma", "Velocità nemica ridotta"),
    "lock":              T("Lock", "Verrouiller", "锁定", "ロック", "잠금", "上鎖", "Закрепить", "Zablokuj", "Bloquear", "Travar", "Sperren", "Kilitle", "Blocca"),
    "more_enemies":      T("More Enemies", "Plus d'ennemis", "更多敌人", "敵が多い", "적 증가", "更多敵人", "Больше врагов", "Więcej wrogów", "Más enemigos", "Mais inimigos", "Mehr Feinde", "Daha fazla düşman", "Più nemici"),
    "number_of_enemies": T("Enemies", "Ennemis", "敌人", "敵", "적", "敵人", "Враги", "Wrogowie", "Enemigos", "Inimigos", "Gegner", "Düşmanlar", "Nemici"),
    "pet":               T("Pet", "Familier", "宠物", "ペット", "펫", "寵物", "Питомец", "Zwierzak", "Mascota", "Mascote", "Haustier", "Evcil Hayvan", "Mascotte"),
    "pickup":            T("Pickup", "Ramassable", "拾取", "拾得", "픽업", "拾取", "Подбираемое", "Podnoszone", "Recogible", "Coletável", "Aufhebbar", "Toplanabilir", "Raccoglibile"),
    "stand_still":       T("Stand Still", "Immobile", "静止", "その場に留まる", "제자리 정지", "靜止", "Стоять на месте", "Stać w miejscu", "Quieto", "Ficar parado", "Stillstehen", "Olduğu yerde dur", "Stare fermo"),
    "stat_armor":        T("Armor", "Armure", "护甲", "防御力", "방어구", "盔甲", "Броня", "Pancerz", "Armadura", "Armadura", "Rüstung", "Zırh", "Corazza"),
    "stat_attack_speed": T("% Attack Speed", "% Vitesse d'Attaque", "%攻击速度", "攻撃速度(%)", "% 공격 속도", "%攻擊速度", "% скорости атаки", "% prędkości ataku", "% de vel. ataque", "% de velocidade de ataque", "% Angriffstempo", "% Saldırı Hızı", "% di velocità attacco"),
    "stat_crit_chance":  T("% Crit Chance", "% Chance Critique", "%暴击率", "クリティカル率(%)", "% 치명타율", "%爆擊機率", "% вероятности крит. удара", "% szans na traf. kryt.", "% de prob. crít.", "% de chance crítica", "% Krit-Chance", "% Kritik Hasar Olasılığı", "% di prob. critica"),
    "stat_curse":        T("Curse", "Malédiction", "诅咒", "呪い", "저주", "詛咒", "Проклятие", "Klątwa", "Maldición", "Maldição", "Fluch", "Lanet", "Maledizione"),
    "stat_dodge":        T("% Dodge", "% Esquive", "%闪避", "回避率(%)", "% 회피", "%迴避", "Уклонение", "% szans na unik", "% de agilidad", "% de esquiva", "% Ausweichen", "% Kaçınma", "% di schivata"),
    "stat_elemental_damage": T("Elemental Damage", "Dégâts Élémentaires", "元素伤害", "元素ダメージ", "원소 대미지", "屬性傷害", "Стихийный урон", "Obrażenia od żywiołów", "Daño elemental", "Dano elemental", "Elementarschaden", "Element Hasarı", "Danni elementali"),
    "stat_engineering":  T("Engineering", "Ingénierie", "工程学", "エンジニアリング", "엔지니어링", "工程學", "Инженерия", "Inżynieria", "Ingeniería", "Engenharia", "Technik", "Mühendislik", "Ingegneria"),
    "stat_harvesting":   T("Harvesting", "Récolte", "收获", "収穫", "수확", "收穫結算", "Сбор", "Zbieranie", "Recolección", "Coleta", "Ernte", "Toplama", "Raccolto"),
    "stat_hp_regeneration": T("HP Regeneration", "Régénération de PV", "生命再生", "HP再生", "HP 재생", "HP再生", "Восстановление ОЗ", "Regeneracja PZ", "Recuperación de PS", "Recuperação de PV", "HP-Regeneration", "Sağlık Yenileme", "Recupero salute"),
    "stat_lifesteal":    T("% Life Steal", "% Vol de Vie", "%生命窃取", "ライフスティール(%)", "% 생명 훔침", "%生命竊取", "% кражи жизни", "% wysysanego życia", "% de robo de salud", "% de roubo de vida", "% Lebensraub", "% Can Çalma", "% di furto vita"),
    "stat_luck":         T("Luck", "Chance", "幸运", "運", "행운", "運氣", "Удача", "Szczęście", "Suerte", "Sorte", "Glück", "Şans", "Fortuna"),
    "stat_max_hp":       T("Max HP", "PV Max", "最大生命值", "最大HP", "최대 HP", "最大HP", "Макс. ОЗ", "Maks. PZ", "PS máximos", "PV máximo", "Max. HP", "Maks. Sağlık", "PS massimi"),
    "stat_melee_damage": T("Melee Damage", "Dégâts en Mêlée", "近战伤害", "近接ダメージ", "근거리 대미지", "近距離傷害", "Урон в ближнем бою", "Obr. w walce wręcz", "Daño cuerpo a cuerpo", "Dano corpo a corpo", "Nahkampfschaden", "Yakın Saldırı Hasarı", "Danni da mischia"),
    "stat_percent_damage": T("% Damage", "% Dégâts", "%伤害", "ダメージ(%)", "% 대미지", "%傷害", "% урона", "% obrażeń", "% de daño", "% de dano", "% Schaden", "% Hasar", "% di danni"),
    "stat_range":        T("Range", "Portée", "范围", "射程", "범위", "範圍", "Дальность", "Zasięg", "Alcance", "Alcance", "Reichweite", "Menzil", "Portata"),
    "stat_ranged_damage": T("Ranged Damage", "Dégâts à Distance", "远程伤害", "遠距離ダメージ", "원거리 대미지", "範圍傷害", "Урон в дальнем бою", "Obrażenia dystansowe", "Daño a distancia", "Dano de longo alcance", "Fernkampfschaden", "Menzilli Saldırı Hasarı", "Danni da distanza"),
    "stat_speed":        T("% Speed", "% Vitesse", "%速度", "移動速度(%)", "% 속도", "%速度", "% скорости", "% szybkości", "% de velocidad", "% de velocidade", "% Tempo", "% Hız", "% di velocità"),
    "structure":         T("Structure (Preference)", "Structure (Préférence)", "构筑物(偏好)", "構造物(好み)", "구조물(선호)", "構築物(偏好)", "Структура (предпочтение)", "Struktura (preferencja)", "Estructura (Preferencia)", "Estrutura (Preferência)", "Struktur (Präferenz)", "Yapı (Tercih)", "Struttura (Preferenza)"),
    "structure_real":    T("Structure", "Structure", "构筑物", "建造物", "구조", "結構物", "Постройка", "Struktura", "Estructura", "Estrutura", "Konstruktion", "Yapı", "Struttura"),
    "xp_gain":           T("% XP Gain", "% Gain d'XP", "获得%经验", "経験値の獲得量(%)", "% XP 획득", "獲得%XP", "% бонусного опыта", "Zdobywany % PD", "% de XP recibida", "% de EXP ganha", "% XP-Gewinn", "% TP Kazanımı", "% di guadagno PE"),
}

# ---------------------------------------------------------------------------
# ResourcesPanel sections (share structure; only title/label translated)
# ---------------------------------------------------------------------------
# Translate the descriptive English labels. Brand/proper nouns stay identical.
SECTION_LABELS = {
    "Special Thanks": T("Special Thanks", "Remerciements spéciaux", "特别感谢", "特別感谢", "특별 감사", "特別感謝", "Особая благодарность", "Specjalne podziękowania", "Agradecimientos especiales", "Agradecimentos especiais", "Besonderer Dank", "Özel teşekkürler", "Ringraziamenti speciali"),
    "Resources":      T("Resources", "Ressources", "资源", "リソース", "자원", "資源", "Ресурсы", "Zasoby", "Recursos", "Recursos", "Ressourcen", "Kaynaklar", "Risorse"),
    "Community":      T("Community", "Communauté", "社区", "コミュニティ", "커뮤니티", "社區", "Сообщество", "Społeczność", "Comunidad", "Comunidade", "Community", "Topluluk", "Comunità"),
    "Official":       T("Official", "Officiel", "官方", "公式", "공식", "官方", "Официальное", "Oficjalne", "Oficial", "Oficial", "Offiziell", "Resmî", "Ufficiale"),
    "DPS Calculator": T("DPS Calculator", "Calculatrice DPS", "DPS 计算器", "DPS計算機", "DPS 계산기", "DPS 計算機", "Расчёт DPS", "Kalkulator DPS", "Calculadora de DPS", "Calculadora de DPS", "DPS-Rechner", "DPS Hesaplayıcı", "Calcolatore DPS"),
    "Item Efficiency":T("Item Efficiency", "Efficacité des objets", "道具性价比", "アイテム効率", "아이템 효율", "道具性價比", "Эффективность предметов", "Wydajność przedmiotów", "Eficiencia de objetos", "Eficiência de itens", "Gegenstandseffizienz", "Eşya verimliliği", "Efficienza oggetti"),
    "Misc Calculators":T("Misc Calculators", "Calculatrices diverses", "杂项计算器", "その他計算機", "기타 계산기", "雜項計算機", "Прочие калькуляторы", "Różne kalkulatory", "Calculadoras varias", "Calculadoras diversas", "Verschiedene Rechner", "Çeşitli hesaplayıcılar", "Calcolatori vari"),
    "Enemy Calculator":T("Enemy Calculator", "Calculatrice d'ennemis", "敌人计算器", "敵計算機", "적 계산기", "敵人計算機", "Калькулятор врагов", "Kalkulator wrogów", "Calculadora de enemigos", "Calculadora de inimigos", "Feind-Rechner", "Düşman hesaplayıcı", "Calcolatore nemici"),
    "Endless Mode":   T("Endless Mode", "Mode Infini", "无尽模式", "エンドレスモード", "무한 모드", "無盡模式", "Бесконечный режим", "Tryb nieskończony", "Modo infinito", "Modo infinito", "Endlos-Modus", "Sonsuz mod", "Modalità infinita"),
    "Weapons":        T("Weapons", "Armes", "武器", "武器", "무기", "武器", "Оружие", "Bronie", "Armas", "Armas", "Waffen", "Silahlar", "Armi"),
    "Characters":     T("Characters", "Personnages", "角色", "キャラクター", "캐릭터", "角色", "Персонажи", "Postacie", "Personajes", "Personagens", "Charaktere", "Karakterler", "Personaggi"),
    "Items":          T("Items", "Objets", "道具", "アイテム", "아이템", "道具", "Предметы", "Przedmioty", "Objetos", "Itens", "Gegenstände", "Eşyalar", "Oggetti"),
    "Stats":          T("Stats", "Statistiques", "属性", "ステータス", "능력치", "屬性", "Характеристики", "Statystyki", "Estadísticas", "Estatísticas", "Werte", "İstatistikler", "Statistiche"),
    "Enemies":        T("Enemies", "Ennemis", "敌人", "敵", "적", "敵人", "Враги", "Wrogowie", "Enemigos", "Inimigos", "Feinde", "Düşmanlar", "Nemici"),
}

# Build per-language section arrays from a template (urls/brands constant).
def build_sections(lang):
    L = lambda en: SECTION_LABELS[en][lang]
    return [
        {
            "key": "thanks", "icon": "Star", "title": L("Special Thanks"),
            "items": [
                {
                    "brand": "sheets", "subBrand": "sheets", "label": "Brotato MultiTool", "by": "ArosRising",
                    "url": "https://docs.google.com/spreadsheets/d/1qi_KWBH_fQlrXJioDGJQScuRbwfndHzLu4Zj5Ek0Aso/edit?gid=1643867668",
                    "sub": [
                        {"icon": "sheets", "label": L("DPS Calculator"), "url": "https://docs.google.com/spreadsheets/d/1qi_KWBH_fQlrXJioDGJQScuRbwfndHzLu4Zj5Ek0Aso/edit?gid=1374380662"},
                        {"icon": "sheets", "label": L("Item Efficiency"), "url": "https://docs.google.com/spreadsheets/d/1qi_KWBH_fQlrXJioDGJQScuRbwfndHzLu4Zj5Ek0Aso/edit?gid=743336370"},
                        {"icon": "sheets", "label": L("Misc Calculators"), "url": "https://docs.google.com/spreadsheets/d/1qi_KWBH_fQlrXJioDGJQScuRbwfndHzLu4Zj5Ek0Aso/edit?gid=1779030030"},
                        {"icon": "sheets", "label": L("Enemy Calculator"), "url": "https://docs.google.com/spreadsheets/d/1qi_KWBH_fQlrXJioDGJQScuRbwfndHzLu4Zj5Ek0Aso/edit?gid=647636409"},
                        {"icon": "sheets", "label": L("Endless Mode"), "url": "https://docs.google.com/spreadsheets/d/1qi_KWBH_fQlrXJioDGJQScuRbwfndHzLu4Zj5Ek0Aso/edit?gid=1720835033"},
                    ],
                },
                {"brand": "steam", "label": "Improved Tooltip", "by": "WL", "url": "https://steamcommunity.com/sharedfiles/filedetails/?id=3019195689"},
            ],
        },
        {
            "key": "resources", "icon": "Files", "title": L("Resources"),
            "items": [
                {
                    "brand": "wiki", "subBrand": "wiki", "label": "Wiki",
                    "url": "https://brotato.wiki.spellsandguns.com/Brotato_Wiki",
                    "sub": [
                        {"icon": "weapon", "label": L("Weapons"), "url": "https://brotato.wiki.spellsandguns.com/Weapons"},
                        {"icon": "character", "label": L("Characters"), "url": "https://brotato.wiki.spellsandguns.com/Characters"},
                        {"icon": "item", "label": L("Items"), "url": "https://brotato.wiki.spellsandguns.com/Items"},
                        {"icon": "stat", "label": L("Stats"), "url": "https://brotato.wiki.spellsandguns.com/Stats"},
                        {"icon": "enemy", "label": L("Enemies"), "url": "https://brotato.wiki.spellsandguns.com/Enemies"},
                        {"icon": "community", "label": L("Community"), "url": "https://brotato.wiki.spellsandguns.com/Community"},
                    ],
                },
            ],
        },
        {
            "key": "community", "icon": "ChatDotRound", "title": L("Community"),
            "items": [
                {"brand": "discord", "label": "Discord", "url": "https://discord.com/invite/j39jE6k"},
                {"brand": "reddit", "label": "Reddit", "url": "https://www.reddit.com/r/Brotato"},
            ],
        },
        {
            "key": "official", "icon": "OfficeBuilding", "title": L("Official"),
            "items": [
                {"brand": "steam", "label": "Steam", "url": "https://store.steampowered.com/app/1942280/Brotato"},
                {"brand": "x", "label": "X", "url": "https://x.com/Studio_Evil"},
                {"brand": "bilibili", "label": "Bilibili", "url": "https://space.bilibili.com/3546576049932887"},
            ],
        },
    ]

sections = {lang: build_sections(lang) for lang in LANGS}

out = {"strings": strings, "sections": sections, "tag_translations": tag_translations}

CODEX_DIR = Path(__file__).resolve().parent
out_path = CODEX_DIR / "ui_strings.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

print(f"Wrote {out_path}")
print(f"  strings: {len(strings)} keys x {len(LANGS)} langs")
print(f"  sections: {len(sections)} langs")
print(f"  tag_translations: {len(tag_translations)} tags x {len(LANGS)} langs")
