# -*- coding: utf-8 -*-
"""Balance update history (official patch notes since 1.2.0.0, cross-checked with game files).

Two outputs, built by main.py through build_history():
  - per-entry history  {entry id | weapon family id: [{v, lines}]}  -> detail panels
  - mechanics history  [{v, lines}]                                  -> resources page

Entry ops (ENTRY_HISTORY):
  ('snap', old_ref, new_ref)  diff effects / weapon stats / max_nb between two codex data
                              snapshots (git refs of this repo; 'cur' = data being built)
  ('eff', match, old)         current effect (key or text_key == match) vs. a copy with the
                              `old` overrides (dotted keys, e.g. 'extra.value2'), re-rendered
  ('add_eff', match)          effect added
  ('del_eff', effect)         effect removed (raw effect dict, rendered)
  ('start', add, remove)      starting weapon options (ids)
  ('ban', add)                items that no longer appear for the character
  ('no_upgrade', stat)        level-up option no longer offered
  ('start_for', chars)        weapon became a starting option for these characters
  ('new',)                    added to the game
  ('note', N(...))            free text, 13 languages; {@KEY} -> game translation of KEY

Patch notes: other_mods/update_log.txt. Where the notes and the game files disagree, the files
win (e.g. Hiker 1.2.0.0: 5 -> 6 materials every 10 steps). Corrected notes: docs/official-patch-notes-1.2.md.
1.2.0.2-beta0 / beta1 are merged into 1.2.0.2, 1.2.0.4-beta0 / beta1 into 1.2.0.4.

Incremental builds: history_frozen.json holds the rendered history (all languages) of every
frozen version; their definitions below are skipped, so only newer versions are diffed and
`python main.py` needs no git snapshots. New game version: first run
`python main.py --freeze-history` on the current data (freezes every defined version), then
switch to the new game files and add its entries ('snap' previous tag vs 'cur', 'start', 'note'...).
"""
import copy
import difflib
import json
import re
import subprocess
from pathlib import Path

CODEX_DIR = Path(__file__).resolve().parent
LANGS = ['en', 'fr', 'zh', 'ja', 'ko', 'zh_TW', 'ru', 'pl', 'es', 'pt', 'de', 'tr', 'it']
ROMAN = ['I', 'II', 'III', 'IV']

# codex data snapshots (git tags of this repo) by game version
SNAP_1201 = 'v3.4.0'
SNAP_1202 = 'v3.6.0'
SNAP_1204 = 'v1.2.0.4.3'
SNAP_1205 = 'v1.2.0.5.0'


def N(nat=None, **kw):
    """Note text in every language; nat = nature of the change (buff / nerf / rework / fix)."""
    assert set(kw) == set(LANGS), sorted(set(LANGS) ^ set(kw))
    if nat:
        kw['_nat'] = nat
    return kw


# ---------------------------------------------------------------------------
# Per-entry history (newest version first in the output; order here is free)
# ---------------------------------------------------------------------------
FARTHEST = N(nat='buff',
    en='Now targets the farthest enemy in range instead of the closest and keeps tracking it during the swing, so each attack sweeps through more enemies',
    fr="Vise désormais l'ennemi le plus éloigné à portée au lieu du plus proche et le suit pendant le coup, pour balayer plus d'ennemis à chaque attaque",
    zh='现在优先瞄准攻击范围内最远的敌人而非最近的敌人，并在挥击过程中持续追踪目标，每次攻击能扫中更多敌人',
    ja='射程内で最も近い敵ではなく最も遠い敵を狙い、振っている間も追尾するようになり、1回の攻撃でより多くの敵を巻き込む',
    ko='이제 사거리 내 가장 가까운 적이 아닌 가장 먼 적을 노리고 휘두르는 동안 계속 추적해, 한 번 공격할 때 더 많은 적을 맞힘',
    zh_TW='現在優先瞄準攻擊範圍內最遠的敵人而非最近的敵人，並在揮擊過程中持續追蹤目標，每次攻擊能掃中更多敵人',
    ru='Теперь целится в самого дальнего врага в радиусе, а не в ближайшего, и следит за ним во время взмаха, поэтому каждая атака задевает больше врагов',
    pl='Celuje teraz w najdalszego wroga w zasięgu zamiast najbliższego i śledzi go podczas zamachu, więc każdy atak trafia więcej wrogów',
    es='Ahora apunta al enemigo más lejano dentro del alcance en vez del más cercano y lo sigue durante el golpe, para barrer más enemigos en cada ataque',
    pt='Agora mira o inimigo mais distante no alcance em vez do mais próximo e o acompanha durante o golpe, atingindo mais inimigos a cada ataque',
    de='Zielt jetzt auf den entferntesten statt den nächsten Gegner in Reichweite und verfolgt ihn während des Schwungs, damit jeder Angriff mehr Gegner trifft',
    tr='Artık menzildeki en yakın yerine en uzak düşmanı hedefler ve savuruş boyunca onu takip eder; her saldırı daha fazla düşmana çarpar',
    it='Ora mira al nemico più lontano entro la gittata invece del più vicino e lo segue durante il colpo, così ogni attacco travolge più nemici',
)
SWING = N(nat='rework',
    en='Swing animation 1.5× faster (0.48 → 0.32 s) with a longer cooldown: about the same attack rate without Attack Speed, but Attack Speed (which only shortens the cooldown) now helps more',
    fr="Animation du coup 1,5× plus rapide (0,48 → 0,32 s) avec un temps de recharge plus long : cadence à peu près identique sans Vitesse d'attaque, mais la Vitesse d'attaque (qui ne réduit que la recharge) est plus utile",
    zh='挥击动画加快到1.5倍（0.48 → 0.32秒），同时延长攻击冷却：无攻速加成时攻击频率基本不变，但攻速（只缩短冷却部分）的收益更大',
    ja='振りアニメーションが1.5倍速（0.48 → 0.32秒）になり、クールダウンが延長。攻撃速度なしでは攻撃頻度はほぼ同じだが、攻撃速度（クールダウン部分のみ短縮）の効果が大きくなった',
    ko='휘두르기 애니메이션 1.5배 빨라짐 (0.48 → 0.32초), 대신 쿨다운 증가: 공격 속도가 없으면 공격 빈도는 거의 같지만 공격 속도(쿨다운만 줄임)의 효과가 커짐',
    zh_TW='揮擊動畫加快到1.5倍（0.48 → 0.32秒），同時延長攻擊冷卻：無攻速加成時攻擊頻率基本不變，但攻速（只縮短冷卻部分）的收益更大',
    ru='Анимация удара в 1,5 раза быстрее (0,48 → 0,32 с), перезарядка дольше: без скорости атаки темп почти тот же, но скорость атаки (сокращает только перезарядку) теперь полезнее',
    pl='Animacja zamachu 1,5× szybsza (0,48 → 0,32 s) przy dłuższym czasie odnowienia: bez szybkości ataku tempo prawie bez zmian, ale szybkość ataku (skraca tylko odnowienie) daje więcej',
    es='Animación del golpe 1,5× más rápida (0,48 → 0,32 s) con más enfriamiento: casi la misma cadencia sin Velocidad de ataque, pero la Velocidad de ataque (que solo acorta el enfriamiento) rinde más',
    pt='Animação do golpe 1,5× mais rápida (0,48 → 0,32 s) com recarga maior: quase a mesma cadência sem Velocidade de ataque, mas a Velocidade de ataque (que só encurta a recarga) rende mais',
    de='Schwunganimation 1,5× schneller (0,48 → 0,32 s) bei längerer Abklingzeit: ohne Angriffstempo etwa gleiche Angriffsrate, aber Angriffstempo (verkürzt nur die Abklingzeit) wirkt stärker',
    tr='Savurma animasyonu 1,5 kat hızlı (0,48 → 0,32 sn), bekleme süresi uzadı: saldırı hızı olmadan saldırı sıklığı hemen hemen aynı, ama saldırı hızı (yalnızca bekleme süresini kısaltır) daha etkili',
    it="Animazione del colpo 1,5× più veloce (0,48 → 0,32 s) con ricarica più lunga: cadenza quasi uguale senza Velocità d'attacco, ma la Velocità d'attacco (che accorcia solo la ricarica) rende di più",
)
def EXTRA_PICK(w):
    """1.2.0.5: the fixed starting weapon became an extra starting weapon choice."""
    return N(nat='buff',
        en=f'No longer always starts with {{@{w}}}: picks 2 starting weapons instead',
        fr=f'Ne commence plus toujours avec {{@{w}}} : choisit 2 armes de départ à la place',
        zh=f'不再固定获得{{@{w}}}，改为选择2把初始武器',
        ja=f'{{@{w}}}を固定で持たなくなり、代わりに開始武器を2つ選ぶ',
        ko=f'더 이상 {{@{w}}}을(를) 고정으로 들고 시작하지 않고 시작 무기 2개를 고름',
        zh_TW=f'不再固定獲得{{@{w}}}，改為選擇2把初始武器',
        ru=f'Больше не начинает всегда с {{@{w}}}: вместо этого выбирает 2 стартовых оружия',
        pl=f'Nie zaczyna już zawsze z {{@{w}}}: wybiera zamiast tego 2 bronie startowe',
        es=f'Ya no empieza siempre con {{@{w}}}: elige 2 armas iniciales',
        pt=f'Não começa mais sempre com {{@{w}}}: escolhe 2 armas iniciais',
        de=f'Startet nicht mehr fest mit {{@{w}}}, sondern wählt 2 Startwaffen',
        tr=f'Artık her zaman {{@{w}}} ile başlamaz: bunun yerine 2 başlangıç silahı seçer',
        it=f'Non parte più sempre con {{@{w}}}: sceglie invece 2 armi iniziali',
    )


NOMECA = N(nat='fix',
        en='No longer drops Mecha Fruits and cannot pick up those dropped by other players',
        fr='Ne fait plus apparaître de fruits méca et ne peut plus ramasser ceux des autres joueurs',
        zh='不再掉落机械果，也无法拾取其他玩家掉落的机械果',
        ja='メカの果実を落とさなくなり、他のプレイヤーが落としたものも拾えない',
        ko='더 이상 기계 열매가 떨어지지 않으며 다른 플레이어가 떨어뜨린 것도 주울 수 없음',
        zh_TW='不再掉落機械果，也無法拾取其他玩家掉落的機械果',
        ru='Механические плоды больше не выпадают, и подбирать выпавшие у других игроков нельзя',
        pl='Nie wypadają już owoce mecha i nie można podnosić tych upuszczonych przez innych graczy',
        es='Ya no aparecen frutas meca y no puede recoger las que suelten otros jugadores',
        pt='Não dropa mais frutas meca e não pode pegar as que outros jogadores deixarem',
        de='Lässt keine Mecha-Früchte mehr fallen und kann die anderer Spieler nicht aufheben',
        tr='Artık mekanik meyve düşürmez ve diğer oyuncuların düşürdüklerini de alamaz',
        it='Non fa più cadere frutti meca e non può raccogliere quelli degli altri giocatori',
    )

ENTRY_HISTORY = [
    # ---- 1.2.0.0 ----
    ('1.2.0.0', 'character_diver', [('eff', 'enemy_health', {'value': 250})]),
    ('1.2.0.0', 'character_druid', [('eff', 'enemy_fruit_drops', {'value': 3}, {'nat': 'buff'})]),
    ('1.2.0.0', 'character_dwarf', [('eff', 'EFFECT_GAIN_STAT_WHEN_ATTACK_KILLED_ENEMIES', {'extra.value2': 6}, {'nat': 'buff'})]),
    ('1.2.0.0', 'character_hiker', [
        ('eff', 'EFFECT_GOLD_ON_EVERY_STEP', {'value': 5}),
        ('del_eff', {'key': 'stat_speed', 'text_key': '', 'value': -5, 'custom_key': '',
                     'storage_method': 0, 'effect_sign': 3, 'extra': {}}),
    ]),
    ('1.2.0.0', 'character_farmer', [('add_eff', 'item_garden')]),
    ('1.2.0.0', 'character_fisherman', [('eff', 'enemy_gold_drops', {'value': -50})]),
    ('1.2.0.0', 'character_beast_master', [('add_eff', 'item_ratzilla')]),
    ('1.2.0.0', 'character_one_arm', [('add_eff', 'weapon_set_bonus')]),

    # ---- 1.2.0.2 (beta0 + beta1) ----
    ('1.2.0.2', 'character_variant', [('snap', SNAP_1201, SNAP_1202, {'nat': 'rework'})]),
    ('1.2.0.2', 'character_time_shifter', [('no_upgrade', 'stat_dodge')]),
    ('1.2.0.2', 'character_arsonist', [('no_upgrade', 'stat_engineering')]),
    ('1.2.0.2', 'character_generalist', [('start', [], ['weapon_molotov_1'])]),
    ('1.2.0.2', 'character_mad_scientist', [('start', ['weapon_laser_gun_1', 'weapon_carbon_bow_1'],
                                             ['weapon_awl_1', 'weapon_blowgun_1'])]),
    ('1.2.0.2', 'character_one_arm', [('start', [], ['weapon_boomerang_1'])]),
    ('1.2.0.2', 'character_wounded', [('ban', ['item_pocket_watch'])]),
    ('1.2.0.2', 'item_chimera_cells', [('new',)]),
    ('1.2.0.2', 'item_wildfire_mutation', [('note', N(nat='rework',
        en='Now unlocked by default (was the reward for winning a run with {@CHARACTER_MUTANT})',
        fr='Désormais débloqué par défaut (auparavant récompense d\'une victoire avec {@CHARACTER_MUTANT})',
        zh='改为默认解锁（原为使用{@CHARACTER_MUTANT}通关的奖励）',
        ja='最初から解放されるようになった（以前は{@CHARACTER_MUTANT}でクリアした報酬）',
        ko='이제 기본으로 해금됨 (이전: {@CHARACTER_MUTANT}(으)로 승리 시 보상)',
        zh_TW='改為預設解鎖（原為使用{@CHARACTER_MUTANT}通關的獎勵）',
        ru='Теперь открыт по умолчанию (раньше — награда за победу за {@CHARACTER_MUTANT})',
        pl='Teraz odblokowany domyślnie (wcześniej nagroda za wygraną postacią {@CHARACTER_MUTANT})',
        es='Ahora desbloqueado por defecto (antes era la recompensa por ganar con {@CHARACTER_MUTANT})',
        pt='Agora desbloqueado por padrão (antes era a recompensa por vencer com {@CHARACTER_MUTANT})',
        de='Jetzt standardmäßig freigeschaltet (zuvor Belohnung für einen Sieg mit {@CHARACTER_MUTANT})',
        tr='Artık varsayılan olarak açık (önceden {@CHARACTER_MUTANT} ile kazanma ödülüydü)',
        it='Ora sbloccato di default (prima era la ricompensa per una vittoria con {@CHARACTER_MUTANT})',
    ))]),
    ('1.2.0.2', 'item_meca_evolved_leap', [('snap', SNAP_1201, SNAP_1202)]),
    ('1.2.0.2', 'item_mut_evolved_leap', [('snap', SNAP_1201, SNAP_1202)]),
] + [
    ('1.2.0.2', f'item_fossil_{p}', [('snap', SNAP_1201, SNAP_1202)])
    for p in ('tooth', 'right_arm', 'left_leg', 'right_leg', 'spine', 'jaw', 'left_arm', 'skull')
] + [
    # ---- 1.2.0.3 ----
    ('1.2.0.3', 'character_caveman', [('start', [], ['weapon_boomerang_1'])]),

    # ---- 1.2.0.4-beta0 ----
    ('1.2.0.4', 'weapon_carbon_bow', [
        ('snap', SNAP_1202, SNAP_1204),
        ('start_for', ['character_engineer', 'character_well_rounded']),
        ('note', N(nat='fix',
            en='When cursed, its burning damage and landmine damage are now boosted too',
            fr='Une fois maudit, ses dégâts de brûlure et de mine sont désormais aussi augmentés',
            zh='被诅咒时，燃烧伤害和地雷伤害现在也会提高',
            ja='呪われた時、燃焼ダメージと地雷のダメージも強化されるようになった',
            ko='저주받으면 이제 화상 대미지와 지뢰 대미지도 강화됨',
            zh_TW='被詛咒時，燃燒傷害和地雷傷害現在也會提高',
            ru='Под проклятием теперь также усиливается урон от горения и мин',
            pl='Po przeklęciu wzmacniane są teraz także obrażenia od podpalenia i min',
            es='Al estar maldito, ahora también aumenta su daño de quemadura y el de las minas',
            pt='Quando amaldiçoado, o dano de queimadura e o dano das minas agora também aumentam',
            de='Wenn verflucht, werden jetzt auch Brand- und Minenschaden verstärkt',
            tr='Lanetlendiğinde artık yanma hasarı ve mayın hasarı da güçlenir',
            it='Quando maledetto, ora aumentano anche i danni da ustione e delle mine',
        )),
    ]),
    ('1.2.0.4', 'weapon_boomerang', [
        ('snap', SNAP_1202, SNAP_1204),
        ('start_for', ['character_wildling']),
    ]),
    ('1.2.0.4', 'weapon_tranq_rifle', [('snap', SNAP_1202, SNAP_1204, {'nats': ['rework', None, None]})]),
    ('1.2.0.4', 'weapon_molotov', [
        ('snap', SNAP_1202, SNAP_1204),
        ('note', N(nat='buff',
            en='Fire pool size doubled at every tier',
            fr='Taille de la flaque de feu doublée à tous les rangs',
            zh='所有级别的火焰池大小翻倍',
            ja='全ランクで炎の水たまりのサイズが2倍に',
            ko='모든 등급에서 불웅덩이 크기 2배',
            zh_TW='所有級別的火焰池大小翻倍',
            ru='Размер огненной лужи удвоен на всех уровнях',
            pl='Rozmiar kałuży ognia podwojony na wszystkich poziomach',
            es='El tamaño del charco de fuego se duplica en todos los niveles',
            pt='O tamanho da poça de fogo dobra em todos os níveis',
            de='Größe der Feuerlache auf allen Stufen verdoppelt',
            tr='Tüm seviyelerde ateş birikintisinin boyutu iki katına çıktı',
            it='Dimensione della pozza di fuoco raddoppiata a ogni livello',
        )),
        ('note', N(nat='buff',
            en='With piercing, every enemy the projectile passes through leaves a fire pool',
            fr='Avec la perforation, chaque ennemi traversé par le projectile laisse une flaque de feu',
            zh='拥有穿透时，投射物穿过的每个敌人都会留下一个火焰池',
            ja='貫通があると、弾が貫いた敵ごとに炎の水たまりが残る',
            ko='관통이 있으면 투사체가 지나간 적마다 불웅덩이가 생김',
            zh_TW='擁有穿透時，投射物穿過的每個敵人都會留下一個火焰池',
            ru='С пробиванием каждый пробитый снарядом враг оставляет огненную лужу',
            pl='Z przebiciem każdy przebity wróg zostawia kałużę ognia',
            es='Con perforación, cada enemigo atravesado por el proyectil deja un charco de fuego',
            pt='Com perfuração, cada inimigo atravessado pelo projétil deixa uma poça de fogo',
            de='Mit Durchschlag hinterlässt jeder durchbohrte Gegner eine Feuerlache',
            tr='Delme varken merminin içinden geçtiği her düşman bir ateş birikintisi bırakır',
            it='Con la perforazione, ogni nemico attraversato dal proiettile lascia una pozza di fuoco',
        )),
    ]),
    ('1.2.0.4', 'weapon_sticky_grenade', [
        ('snap', SNAP_1202, SNAP_1204, {'nats': [None, None, None, 'buff', 'buff', 'buff', 'buff']}),
        ('note', N(nat='buff',
            en='With piercing, the grenade sticks to every enemy it passes through and keeps flying',
            fr='Avec la perforation, la grenade se colle à chaque ennemi traversé et poursuit sa course',
            zh='拥有穿透时，手雷会粘在穿过的每个敌人身上并继续飞行',
            ja='貫通があると、貫いた敵すべてにグレネードが付着し、そのまま飛び続ける',
            ko='관통이 있으면 수류탄이 지나간 적마다 달라붙고 계속 날아감',
            zh_TW='擁有穿透時，手榴彈會黏在穿過的每個敵人身上並繼續飛行',
            ru='С пробиванием граната прилипает к каждому пробитому врагу и летит дальше',
            pl='Z przebiciem granat przykleja się do każdego przebitego wroga i leci dalej',
            es='Con perforación, la granada se pega a cada enemigo que atraviesa y sigue volando',
            pt='Com perfuração, a granada gruda em cada inimigo atravessado e continua voando',
            de='Mit Durchschlag haftet die Granate an jedem durchbohrten Gegner und fliegt weiter',
            tr='Delme varken el bombası içinden geçtiği her düşmana yapışır ve uçmaya devam eder',
            it='Con la perforazione, la granata si attacca a ogni nemico attraversato e prosegue',
        )),
    ]),
    ('1.2.0.4', 'weapon_flail', [
        ('snap', SNAP_1202, SNAP_1204),
        ('note', N(nat='buff',
            en='Larger hitbox (taller), and the guaranteed-crit zone at the tip is 20% bigger',
            fr='Zone de frappe agrandie (plus haute) et zone de critique garanti au bout 20 % plus grande',
            zh='攻击判定区域纵向增大，末端必定暴击的判定区域扩大20%',
            ja='攻撃判定が縦に拡大し、先端の確定クリティカル範囲が20%拡大',
            ko='공격 판정이 세로로 커지고, 끝부분의 확정 치명타 범위가 20% 확대',
            zh_TW='攻擊判定區域縱向增大，末端必定暴擊的判定區域擴大20%',
            ru='Зона поражения выше, а зона гарантированного крита на конце больше на 20%',
            pl='Większy (wyższy) obszar trafienia, a strefa pewnego trafienia krytycznego na końcu jest o 20% większa',
            es='Zona de impacto más alta y la zona de crítico garantizado en la punta es un 20% mayor',
            pt='Área de acerto mais alta, e a zona de crítico garantido na ponta é 20% maior',
            de='Größere (höhere) Trefferzone, die Zone für garantierte Krits an der Spitze ist 20% größer',
            tr='Vuruş alanı dikeyde büyüdü, uçtaki kesin kritik alanı %20 genişledi',
            it='Area di colpo più alta e la zona di critico garantito sulla punta è più grande del 20%',
        )),
    ]),
    ('1.2.0.4', 'item_chimera_cells', [('snap', SNAP_1202, SNAP_1204)]),
    ('1.2.0.4', 'character_engineer', [('start', ['weapon_carbon_bow_1'], [])]),
    ('1.2.0.4', 'character_well_rounded', [('start', ['weapon_carbon_bow_1'], [])]),
    ('1.2.0.4', 'character_wildling', [('start', ['weapon_boomerang_1'], ['weapon_flail_1'])]),
    ('1.2.0.4', 'character_caveman', [('note', N(nat='buff',
        en='As long as at least one weapon is ignited, the fog does not thicken in the next wave',
        fr='Tant qu\'au moins une arme est enflammée, le brouillard ne s\'épaissit pas à la vague suivante',
        zh='只要点燃了至少一把武器，下一波的迷雾就不会继续变浓',
        ja='武器を1つ以上点火していれば、次のウェーブで霧が濃くならない',
        ko='무기를 하나 이상 점화하면 다음 웨이브에 안개가 더 짙어지지 않음',
        zh_TW='只要點燃了至少一把武器，下一波的迷霧就不會繼續變濃',
        ru='Пока подожжено хотя бы одно оружие, туман в следующей волне не сгущается',
        pl='Dopóki co najmniej jedna broń jest podpalona, mgła nie gęstnieje w następnej fali',
        es='Mientras al menos un arma esté encendida, la niebla no se espesa en la siguiente oleada',
        pt='Enquanto ao menos uma arma estiver acesa, a névoa não fica mais densa na próxima onda',
        de='Solange mindestens eine Waffe entzündet ist, wird der Nebel in der nächsten Welle nicht dichter',
        tr='En az bir silah tutuşturulduğu sürece sis bir sonraki dalgada yoğunlaşmaz',
        it='Finché almeno un\'arma è accesa, la nebbia non si infittisce nell\'ondata successiva',
    ))]),
    # ---- 1.2.0.4-beta1 ----
    ('1.2.0.4', 'weapon_whip', [('note', FARTHEST)]),
    ('1.2.0.4', 'weapon_flail', [('note', FARTHEST)]),
    ('1.2.0.4', 'weapon_crowbar', [('snap', SNAP_1202, SNAP_1204, {'nats': [None, 'buff', None, 'buff', 'buff', 'buff']})]),   # fewer kills per turret
    ('1.2.0.4', 'weapon_awl', [('snap', SNAP_1202, SNAP_1204, {'nat': 'buff'})]),
    ('1.2.0.4', 'weapon_sticky_grenade', [
        ('note', N(nat='fix',
            en='Bounces off the arena edges instead of exploding outside the playable area',
            fr="Rebondit sur les bords de l'arène au lieu d'exploser hors de la zone jouable",
            zh='现在会从场地边界反弹，而不是落到可游玩区域外爆炸',
            ja='プレイエリア外で爆発せず、アリーナの端で跳ね返るようになった',
            ko='플레이 영역 밖에서 폭발하지 않고 경기장 가장자리에서 튕겨 나옴',
            zh_TW='現在會從場地邊界反彈，而不是落到可遊玩區域外爆炸',
            ru='Отскакивает от краёв арены, а не взрывается за пределами игровой зоны',
            pl='Odbija się od krawędzi areny zamiast wybuchać poza obszarem gry',
            es='Rebota en los bordes de la arena en lugar de explotar fuera de la zona jugable',
            pt='Ricocheteia nas bordas da arena em vez de explodir fora da área jogável',
            de='Prallt am Arenarand ab, statt außerhalb des Spielbereichs zu explodieren',
            tr='Oynanabilir alanın dışında patlamak yerine arena kenarlarından seker',
            it="Rimbalza sui bordi dell'arena invece di esplodere fuori dall'area di gioco",
        )),
    ]),
    ('1.2.0.4', 'item_lost_organ', [('snap', SNAP_1202, SNAP_1204)]),
    ('1.2.0.4', 'item_sunken_bell', [('snap', SNAP_1202, SNAP_1204)]),
    ('1.2.0.4', 'character_wounded', [('ban', ['item_magma_boots'])]),
    ('1.2.0.4', 'character_bull', [('note', NOMECA)]),
    ('1.2.0.4', 'character_beast_master', [('note', NOMECA)]),
    ('1.2.0.4', 'character_hiker', [('start', ['weapon_spoon_1'], ['weapon_meat_tenderizer_1'])]),
    ('1.2.0.4', 'character_one_arm', [('note', N(nat='fix',
        en='Its weapon class bonus can no longer be copied by mutation',
        fr="Son bonus de classe d'arme ne peut plus être copié par la mutation",
        zh='武器类别加成无法再被异变复制',
        ja='武器種類ボーナスが変異でコピーされなくなった',
        ko='무기 분류 보너스를 더 이상 돌연변이로 복제할 수 없음',
        zh_TW='武器類別加成無法再被異變複製',
        ru='Бонус класса оружия больше нельзя скопировать мутацией',
        pl='Premii klasy broni nie da się już skopiować mutacją',
        es='Su bonificación de clase de arma ya no puede copiarse con mutación',
        pt='Seu bônus de classe de arma não pode mais ser copiado pela mutação',
        de='Sein Waffenklassenbonus kann nicht mehr per Mutation kopiert werden',
        tr='Silah sınıfı bonusu artık mutasyonla kopyalanamaz',
        it="Il suo bonus di classe d'arma non può più essere copiato dalla mutazione",
    ))]),
    # ---- 1.2.0.4 release ----
    ('1.2.0.4', 'character_druid', [('start', [], ['weapon_meat_tenderizer_1'])]),
    ('1.2.0.4', 'character_hunter', [('ban', ['item_lost_organ'])]),
    ('1.2.0.4', 'character_knight', [('ban', ['item_lost_organ'])]),
    ('1.2.0.4', 'character_sailor', [('ban', ['item_lost_organ'])]),
    ('1.2.0.4', 'item_dart_trap', [('snap', SNAP_1202, SNAP_1204, {'nat': 'buff'})]),
    ('1.2.0.4', 'item_bleeding_turret', [('snap', SNAP_1202, SNAP_1204)]),
    ('1.2.0.4', 'character_arsonist', [('note', N(nat='buff',
        en='{@STAT_ELEMENTAL_DAMAGE} and explosive items now appear more often in the shop',
        fr="Les objets de {@STAT_ELEMENTAL_DAMAGE} et explosifs apparaissent plus souvent en boutique",
        zh='{@STAT_ELEMENTAL_DAMAGE}类和爆炸类道具会更频繁地出现在商店中',
        ja='{@STAT_ELEMENTAL_DAMAGE}系と爆発系のアイテムがショップに出やすくなった',
        ko='{@STAT_ELEMENTAL_DAMAGE} 및 폭발 아이템이 상점에 더 자주 등장',
        zh_TW='{@STAT_ELEMENTAL_DAMAGE}類和爆炸類道具會更頻繁地出現在商店中',
        ru='Предметы на {@STAT_ELEMENTAL_DAMAGE} и взрывы чаще появляются в магазине',
        pl='Przedmioty na {@STAT_ELEMENTAL_DAMAGE} i wybuchowe częściej pojawiają się w sklepie',
        es='Los objetos de {@STAT_ELEMENTAL_DAMAGE} y explosivos aparecen más a menudo en la tienda',
        pt='Itens de {@STAT_ELEMENTAL_DAMAGE} e explosivos aparecem com mais frequência na loja',
        de='Gegenstände für {@STAT_ELEMENTAL_DAMAGE} und Explosionen erscheinen öfter im Shop',
        tr='{@STAT_ELEMENTAL_DAMAGE} ve patlayıcı eşyalar mağazada daha sık çıkar',
        it='Gli oggetti di {@STAT_ELEMENTAL_DAMAGE} ed esplosivi compaiono più spesso nel negozio',
    ))]),
    ('1.2.0.4', 'item_pyromaniac', [('note', N(nat='fix',
        en='Burning from pets and turrets now stacks too, just like burning from weapons',
        fr='La brûlure des familiers et des tourelles se cumule désormais aussi, comme celle des armes',
        zh='宠物和炮塔造成的燃烧现在也会像武器造成的燃烧一样叠加',
        ja='ペットとタレットの燃焼も、武器の燃焼と同じように重なるようになった',
        ko='이제 펫과 포탑의 화상도 무기의 화상처럼 중첩됨',
        zh_TW='寵物和砲塔造成的燃燒現在也會像武器造成的燃燒一樣疊加',
        ru='Горение от питомцев и турелей теперь тоже складывается, как от оружия',
        pl='Podpalenie od zwierzaków i wieżyczek teraz też się kumuluje, tak jak od broni',
        es='La quemadura de mascotas y torretas ahora también se acumula, igual que la de las armas',
        pt='A queimadura de mascotes e torretas agora também acumula, como a das armas',
        de='Brand von Haustieren und Geschützen stapelt sich jetzt ebenfalls, wie der von Waffen',
        tr='Evcil hayvan ve taretlerin yanması da artık silahlarınki gibi birikir',
        it="L'ustione di animali e torrette ora si accumula come quella delle armi",
    ))]),
    ('1.2.0.4', 'weapon_cestus', [('note', N(nat='fix',
        en='When cursed, the Knockback needed for double damage now drops to 6–8 instead of rising',
        fr="Une fois maudit, le Recul requis pour doubler les dégâts baisse désormais à 6–8 au lieu d'augmenter",
        zh='被诅咒时，触发双倍伤害所需的击退改为降低到 6–8，不再提高',
        ja='呪われた時、ダメージ2倍に必要なノックバックが上がらず、6～8に下がるようになった',
        ko='저주받으면 대미지 2배에 필요한 넉백이 오르지 않고 6~8로 낮아짐',
        zh_TW='被詛咒時，觸發雙倍傷害所需的擊退改為降低到 6–8，不再提高',
        ru='Под проклятием отбрасывание, нужное для двойного урона, теперь снижается до 6–8, а не растёт',
        pl='Po przeklęciu odrzut potrzebny do podwójnych obrażeń spada teraz do 6–8 zamiast rosnąć',
        es='Al estar maldito, el Retroceso necesario para el doble de daño ahora baja a 6–8 en lugar de subir',
        pt='Quando amaldiçoado, o Repulsão necessário para dano dobrado agora cai para 6–8 em vez de subir',
        de='Wenn verflucht, sinkt der für doppelten Schaden nötige Rückstoß jetzt auf 6–8, statt zu steigen',
        tr='Lanetlendiğinde çift hasar için gereken geri itme artık artmak yerine 6–8\'e düşer',
        it="Quando maledetto, il Contraccolpo necessario per il doppio dei danni ora scende a 6–8 invece di salire",
    ))]),
    # ---- 1.2.0.5 ----
    ('1.2.0.5', 'weapon_whip', [('snap', SNAP_1204, SNAP_1205, {'nat': 'rework'}), ('note', SWING)]),
    ('1.2.0.5', 'weapon_flail', [('snap', SNAP_1204, SNAP_1205, {'nat': 'rework'}), ('note', SWING)]),
    ('1.2.0.5', 'weapon_awl', [
        ('snap', SNAP_1204, SNAP_1205),
        ('start_for', ['character_wildling']),
        ('note', N(nat='buff',
            en='Weapon size +15%',
            fr="Taille de l'arme +15 %",
            zh='武器体积增大15%',
            ja='武器のサイズ+15%',
            ko='무기 크기 +15%',
            zh_TW='武器體積增大15%',
            ru='Размер оружия +15%',
            pl='Rozmiar broni +15%',
            es='Tamaño del arma +15%',
            pt='Tamanho da arma +15%',
            de='Waffengröße +15%',
            tr='Silah boyutu +%15',
            it="Dimensione dell'arma +15%",
        )),
    ]),
    ('1.2.0.5', 'weapon_shovel', [
        ('snap', SNAP_1204, SNAP_1205),
        ('note', N(nat='buff',
            en='The dig chance is no longer divided by (1 + crates already dropped this wave); the tooltip shows how many crates it has dug up',
            fr="La chance de déterrer n'est plus divisée par (1 + caisses déjà tombées cette vague) ; l'infobulle indique le nombre de caisses déterrées",
            zh='挖出箱子的几率不再除以（1 + 本波已掉落的箱子数）；武器说明显示累计挖出的箱子数',
            ja='掘り出し確率が（1 + このウェーブで既に出た箱の数）で割られなくなった。説明に掘り出した箱の数が表示される',
            ko='상자를 파낼 확률이 더 이상 (1 + 이번 웨이브에 이미 나온 상자 수)로 나뉘지 않음. 설명에 파낸 상자 수가 표시됨',
            zh_TW='挖出箱子的機率不再除以（1 + 本波已掉落的箱子數）；武器說明顯示累計挖出的箱子數',
            ru='Шанс выкопать ящик больше не делится на (1 + ящики, уже выпавшие в этой волне); в подсказке показано число выкопанных ящиков',
            pl='Szansa na wykopanie nie jest już dzielona przez (1 + skrzynki, które już wypadły w tej fali); opis pokazuje liczbę wykopanych skrzynek',
            es='La probabilidad de desenterrar ya no se divide entre (1 + cajas ya caídas en esta oleada); la descripción muestra las cajas desenterradas',
            pt='A chance de desenterrar não é mais dividida por (1 + caixas já dropadas nesta onda); a descrição mostra quantas caixas foram desenterradas',
            de='Die Grabchance wird nicht mehr durch (1 + in dieser Welle bereits gefallene Kisten) geteilt; der Tooltip zeigt die ausgegrabenen Kisten',
            tr='Kazma şansı artık (1 + bu dalgada zaten düşen sandık sayısı) ile bölünmez; açıklama kazılan sandık sayısını gösterir',
            it='La probabilità di dissotterrare non è più divisa per (1 + casse già cadute in questa ondata); la descrizione mostra le casse dissotterrate',
        )),
    ]),
    ('1.2.0.5', 'weapon_crowbar', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_meat_tenderizer', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_pan_flute', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_blowgun', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_combat_shotgun', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_machinegun', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_sticky_grenade', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'weapon_lute', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'item_hungry_hungry_dinosaur', [
        ('snap', SNAP_1204, SNAP_1205, {'nat': 'rework'}),
        ('note', N(nat='buff',
            en='Each dinosaur counts its own fruits (shown in its tooltip); it grows with every fruit, reaching double size (and bite range) at 20, and walks to the nearest fruit on the map when idle',
            fr="Chaque dinosaure compte ses propres fruits (affichés dans son infobulle) ; il grandit à chaque fruit, atteint le double de sa taille (et de sa portée de morsure) à 20, et va vers le fruit le plus proche quand il est inactif",
            zh='每只小恐龙分别记录吃掉的果子数（显示在各自的道具说明中）；每吃一个果子体型变大，吃满20个时体型和撕咬范围翻倍；空闲时会前往地图上最近的果子',
            ja='恐竜ごとに食べた果実を数える（説明に表示）。果実を食べるたびに大きくなり、20個で2倍のサイズ（噛みつき範囲も）に。暇なときはマップ上の最も近い果実へ向かう',
            ko='공룡마다 먹은 열매 수를 따로 셈 (설명에 표시). 열매를 먹을 때마다 커지며 20개에서 크기(와 물기 범위)가 2배. 할 일이 없으면 맵에서 가장 가까운 열매로 이동',
            zh_TW='每隻小恐龍分別記錄吃掉的果子數（顯示在各自的道具說明中）；每吃一個果子體型變大，吃滿20個時體型和撕咬範圍翻倍；空閒時會前往地圖上最近的果子',
            ru='Каждый динозавр считает свои фрукты (видно в подсказке); растёт с каждым фруктом, к 20 становится вдвое больше (как и радиус укуса), а без дела идёт к ближайшему фрукту на карте',
            pl='Każdy dinozaur liczy własne owoce (widać w opisie); rośnie z każdym owocem, przy 20 osiąga podwójny rozmiar (i zasięg ugryzienia), a bezczynny idzie do najbliższego owocu na mapie',
            es='Cada dinosaurio cuenta sus propias frutas (en su descripción); crece con cada fruta, llega al doble de tamaño (y alcance del mordisco) con 20, y si está inactivo va a la fruta más cercana del mapa',
            pt='Cada dinossauro conta as próprias frutas (na descrição); cresce a cada fruta, chega ao dobro do tamanho (e do alcance da mordida) com 20, e quando ocioso vai até a fruta mais próxima do mapa',
            de='Jeder Dino zählt seine eigenen Früchte (im Tooltip); er wächst mit jeder Frucht, erreicht bei 20 doppelte Größe (und Bissreichweite) und läuft untätig zur nächsten Frucht auf der Karte',
            tr='Her dinozor kendi meyvelerini sayar (açıklamasında görünür); her meyveyle büyür, 20\'de iki kat boyuta (ve ısırma menziline) ulaşır, boştayken haritadaki en yakın meyveye gider',
            it='Ogni dinosauro conta i propri frutti (nella descrizione); cresce a ogni frutto, raggiunge il doppio della taglia (e della portata del morso) a 20 e, se inattivo, va al frutto più vicino sulla mappa',
        )),
    ]),
    ('1.2.0.5', 'item_virus', [('snap', SNAP_1204, SNAP_1205, {'nat': 'rework'})]),
    ('1.2.0.5', 'item_dart_trap', [('note', N(nat='buff',
        en='Darts gain 1 Piercing', fr='Les fléchettes gagnent 1 de perforation', zh='飞箭新增1点穿透',
        ja='矢に貫通1を追加', ko='다트에 관통 1 추가', zh_TW='飛箭新增1點穿透', ru='Дротики получают 1 пробивание',
        pl='Strzałki zyskują 1 przebicie', es='Los dardos ganan 1 de perforación', pt='Os dardos ganham 1 de perfuração',
        de='Pfeile erhalten 1 Durchschlag', tr='Oklar 1 delme kazanır', it='I dardi ottengono 1 di perforazione',
    ))]),
    ('1.2.0.5', 'item_wildfire_mutation', [('note', N(nat='buff',
        en='When a mutating item is replaced by a higher-tier one, one effect of the replaced item is copied to the {@ITEM_TUMOR}',
        fr="Quand un objet en mutation est remplacé par un objet de rang supérieur, un effet de l'objet remplacé est copié sur la {@ITEM_TUMOR}",
        zh='异变的道具被更高品质的道具替换时，被替换道具的一项效果会复制到{@ITEM_TUMOR}上',
        ja='変異中のアイテムが上位ランクのアイテムに置き換わると、置き換えられたアイテムの効果が1つ{@ITEM_TUMOR}にコピーされる',
        ko='변이 중인 아이템이 더 높은 등급으로 교체되면 교체된 아이템의 효과 하나가 {@ITEM_TUMOR}에 복제됨',
        zh_TW='異變的道具被更高品質的道具替換時，被替換道具的一項效果會複製到{@ITEM_TUMOR}上',
        ru='Когда мутирующий предмет заменяется предметом более высокого уровня, один эффект заменённого предмета копируется на {@ITEM_TUMOR}',
        pl='Gdy mutujący przedmiot zostaje zastąpiony przedmiotem wyższego poziomu, jeden efekt zastąpionego przedmiotu jest kopiowany na {@ITEM_TUMOR}',
        es='Cuando un objeto en mutación se sustituye por uno de nivel superior, un efecto del objeto sustituido se copia en el {@ITEM_TUMOR}',
        pt='Quando um item em mutação é substituído por um de nível superior, um efeito do item substituído é copiado para o {@ITEM_TUMOR}',
        de='Wird ein mutierender Gegenstand durch einen höherstufigen ersetzt, wird ein Effekt des ersetzten Gegenstands auf den {@ITEM_TUMOR} kopiert',
        tr='Mutasyona uğrayan eşya daha yüksek seviyeli bir eşyayla değiştirilince, değiştirilen eşyanın bir efekti {@ITEM_TUMOR} üzerine kopyalanır',
        it="Quando un oggetto in mutazione viene sostituito da uno di livello superiore, un effetto dell'oggetto sostituito viene copiato sul {@ITEM_TUMOR}",
    ))]),
    ('1.2.0.5', 'item_lifeform_scanner', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'item_used_lifeform_scanner', [('snap', SNAP_1204, SNAP_1205)]),
    ('1.2.0.5', 'item_doc_moth', [('note', N(nat='fix',
        en='No longer appears for characters who can\'t use Lifesteal and HP Regeneration ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        fr='N\'apparaît plus pour les personnages qui ne peuvent pas utiliser le Vol de vie et la Régénération ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        zh='不再出现在无法使用生命窃取和生命再生的角色的商店中（{@CHARACTER_CHUNKY}、{@CHARACTER_DRUID}、{@CHARACTER_GOLEM}、{@CHARACTER_VETERAN}）',
        ja='ライフスティールとHP再生を使えないキャラクター（{@CHARACTER_CHUNKY}、{@CHARACTER_DRUID}、{@CHARACTER_GOLEM}、{@CHARACTER_VETERAN}）には出なくなった',
        ko='생명 흡수와 HP 재생을 쓸 수 없는 캐릭터({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})에게 더 이상 등장하지 않음',
        zh_TW='不再出現在無法使用生命竊取和生命再生的角色的商店中（{@CHARACTER_CHUNKY}、{@CHARACTER_DRUID}、{@CHARACTER_GOLEM}、{@CHARACTER_VETERAN}）',
        ru='Больше не появляется у персонажей, которым недоступны вампиризм и регенерация ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        pl='Nie pojawia się już u postaci, które nie mogą korzystać z kradzieży życia i regeneracji ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        es='Ya no aparece para personajes que no pueden usar Robo de vida ni Regeneración ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        pt='Não aparece mais para personagens que não podem usar Roubo de vida e Regeneração ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        de='Erscheint nicht mehr bei Charakteren, die Lebensraub und HP-Regeneration nicht nutzen können ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        tr='Can çalma ve can yenilenmesini kullanamayan karakterlerde artık çıkmaz ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
        it='Non compare più per i personaggi che non possono usare Rubavita e Rigenerazione ({@CHARACTER_CHUNKY}, {@CHARACTER_DRUID}, {@CHARACTER_GOLEM}, {@CHARACTER_VETERAN})',
    ))]),
] + [
    ('1.2.0.5', f'item_{p}', [('snap', SNAP_1204, SNAP_1205)])
    for p in ('turret', 'landmines', 'bleeding_turret', 'exothermic_reaction', 'fossil_right_leg',
              'fossil_left_leg', 'fossil_left_arm', 'fossil_jaw', 'fossil_skull', 'jamming_backpack', 'mud_lover',
              'predators_claw', 'rusty_antenna', 'smelly_rafflesia', 'titanium_excess')
] + [
    ('1.2.0.5', f'character_{c}', [('snap', SNAP_1204, SNAP_1205)])
    for c in ('time_shifter', 'droid')
] + [
    ('1.2.0.5', f'character_{c}', [('note', EXTRA_PICK(w))])
    for c, w in (('brawler', 'WEAPON_FIST'), ('crazy', 'WEAPON_KNIFE'), ('ranger', 'WEAPON_PISTOL'),
                 ('engineer', 'WEAPON_WRENCH'), ('wildling', 'WEAPON_STICK'))
] + [
    ('1.2.0.5', f'character_{c}', [('ban', ['item_doc_moth'])]) for c in ('chunky', 'druid', 'golem', 'veteran')
] + [
    ('1.2.0.5', 'character_wildling', [('start', ['weapon_awl_1'], [])]),
    ('1.2.0.5', 'character_sick', [('start', [], ['weapon_meat_tenderizer_1'])]),
    ('1.2.0.5', 'character_king', [('start', [], ['weapon_tranq_rifle_2'], {'nat': 'nerf'})]),
    ('1.2.0.5', 'character_builder', [('start', [], ['weapon_boomerang_1'], {'nat': 'nerf'}), ('ban', ['weapon_boomerang_1'], {'nat': 'nerf'})]),
    ('1.2.0.5', 'character_droid', [('ban', ['item_pocket_watch'])]),
    ('1.2.0.5', 'character_survivor', [('ban', ['item_titanium_excess'])]),

    # ---- 1.2.0.6 ----
    ('1.2.0.6', 'character_archaeologist', [('start', ['weapon_revolver_1'], [])]),
    ('1.2.0.6', 'weapon_revolver', [('start_for', ['character_archaeologist'])]),
    ('1.2.0.6', 'character_arsonist', [('ban', ['item_reinforced_steel'], {'nat': 'fix'})]),

    # ---- 1.2.0.8 ----
    ('1.2.0.8', 'character_sick', [('start', [], ['weapon_sticky_grenade_1', 'weapon_molotov_1'])]),
    ('1.2.0.8', 'character_diver', [('start', [], ['weapon_blowgun_1'])]),
    ('1.2.0.8', 'character_droid', [('start', [], ['weapon_medical_gun_1'])]),
    ('1.2.0.8', 'character_arsonist', [('ban', ['item_strange_book', 'item_nail', 'item_toolbox', 'item_pencil'])]),
    ('1.2.0.8', 'character_time_shifter', [
        ('start', [], ['weapon_pruner_1']),
        ('ban', ['item_adrenaline', 'item_chameleon', 'item_gambling_token', 'item_ghost_outfit',
                 'item_cape', 'item_retromations_hoodie', 'item_riposte']),
    ]),
    ('1.2.0.8', 'character_wounded', [('ban', ['item_infected_skin'])]),
    ('1.2.0.8', 'character_sailor', [('note', N(nat='fix',
        en='The damage bonus against cursed enemies no longer applies to Mecha and Mutant enemies',
        fr="Le bonus de dégâts contre les ennemis maudits ne s'applique plus aux ennemis mécas et mutants",
        zh='对被诅咒敌人的伤害加成不再作用于机械化和异变敌人',
        ja='呪われた敵へのダメージボーナスが、メカ化・変異した敵には適用されなくなった',
        ko='저주받은 적에 대한 대미지 보너스가 더 이상 기계화 및 돌연변이 적에게 적용되지 않음',
        zh_TW='對受詛咒敵人的傷害加成不再作用於機械化和異變敵人',
        ru='Бонус к урону по проклятым врагам больше не действует на меха-врагов и мутантов',
        pl='Premia do obrażeń przeciwko przeklętym wrogom nie działa już na wrogów mecha i mutantów',
        es='La bonificación de daño contra enemigos con maldición ya no se aplica a los enemigos mecha y mutantes',
        pt='O bônus de dano contra inimigos amaldiçoados não se aplica mais a inimigos Mecha e Mutantes',
        de='Der Schadensbonus gegen verfluchte Gegner gilt nicht mehr für Mecha- und Mutanten-Gegner',
        tr='Lanetli düşmanlara karşı hasar bonusu artık Meka ve Mutant düşmanlara uygulanmaz',
        it='Il bonus ai danni contro i nemici maledetti non si applica più ai nemici Mecha e Mutanti'))]),
    ('1.2.0.8', 'item_hungry_hungry_dinosaur', [('note', N(nat='fix',
        en='Keeps its eaten fruits and size when a mutation re-adds it or rebuilds the {@ITEM_TUMOR}',
        fr="Conserve les fruits mangés et sa taille quand une mutation l'ajoute à nouveau ou reconstruit la {@ITEM_TUMOR}",
        zh='异变重新添加该宠物或重建{@ITEM_TUMOR}时，保留已吃的果子数和体型',
        ja='変異でこのペットが追加し直されたり{@ITEM_TUMOR}が作り直されたりしても、食べたフルーツの数と大きさを維持する',
        ko='돌연변이로 이 펫이 다시 추가되거나 {@ITEM_TUMOR}이(가) 다시 만들어져도 먹은 과일 수와 크기가 유지됨',
        zh_TW='異變重新加入該寵物或重建{@ITEM_TUMOR}時，保留已吃的果實數和體型',
        ru='Сохраняет съеденные фрукты и размер, когда мутация добавляет его заново или пересобирает {@ITEM_TUMOR}',
        pl='Zachowuje zjedzone owoce i rozmiar, gdy mutacja dodaje go ponownie lub odtwarza {@ITEM_TUMOR}',
        es='Conserva las frutas comidas y el tamaño cuando una mutación lo vuelve a añadir o reconstruye el {@ITEM_TUMOR}',
        pt='Mantém as frutas comidas e o tamanho quando uma mutação o adiciona de novo ou reconstrói o {@ITEM_TUMOR}',
        de='Behält gefressene Früchte und Größe, wenn eine Mutation ihn neu hinzufügt oder den {@ITEM_TUMOR} neu aufbaut',
        tr='Bir mutasyon onu yeniden eklediğinde veya {@ITEM_TUMOR} yeniden oluşturulduğunda yediği meyveleri ve boyutunu korur',
        it='Mantiene i frutti mangiati e la taglia quando una mutazione lo aggiunge di nuovo o ricostruisce il {@ITEM_TUMOR}'))]),
]


# moved from the mechanics history: mutation rules about one character / item
ENTRY_HISTORY += [
    ('1.2.0.4', 'item_scared_sausage', [('note', N(nat='fix',
        en="Mutation: its burn chance can be copied even when burn chance is already 100%, since each copy still adds damage. The copy's burning damage scales with mutation strength",
        fr='Mutation : sa chance de brûlure peut être copiée même à 100 %, car chaque copie ajoute des dégâts. Les dégâts de brûlure copiés suivent la puissance de mutation',
        zh='异变：燃烧几率已达100%时仍可复制此效果，因为每次复制依然会增加伤害。复制的燃烧伤害随异变强度缩放',
        ja='変異：燃焼確率が100%でもこの効果をコピーできる（コピーごとにダメージが増えるため）。コピーされた燃焼ダメージは変異の強度に応じて変わる',
        ko='돌연변이: 화상 확률이 이미 100%여도 이 효과를 복제 가능 (복제할 때마다 대미지가 늘어나므로). 복제된 화상 대미지는 돌연변이 강도에 비례',
        zh_TW='異變：燃燒機率已達100%時仍可複製此效果，因為每次複製依然會增加傷害。複製的燃燒傷害隨異變強度縮放',
        ru='Мутация: шанс поджога копируется даже при 100%, ведь каждая копия добавляет урон. Урон горения копии зависит от силы мутации',
        pl='Mutacja: szansę na podpalenie można kopiować nawet przy 100%, bo każda kopia dodaje obrażenia. Obrażenia od podpalenia kopii skalują się z siłą mutacji',
        es='Mutación: su probabilidad de quemadura se puede copiar aunque ya sea del 100%, pues cada copia añade daño. El daño de quemadura copiado escala con la potencia de la mutación',
        pt='Mutação: sua chance de queimadura pode ser copiada mesmo já em 100%, pois cada cópia ainda adiciona dano. O dano de queimadura copiado escala com a força da mutação',
        de='Mutation: Die Brandchance kann auch bei 100% kopiert werden, da jede Kopie weiteren Schaden bringt. Der kopierte Brandschaden skaliert mit der Mutationsstärke',
        tr='Mutasyon: yanma şansı zaten %100 olsa da kopyalanabilir, çünkü her kopya hasar ekler. Kopyanın yanma hasarı mutasyon gücüyle ölçeklenir',
        it='Mutazione: la probabilità di ustione si può copiare anche se già al 100%, perché ogni copia aggiunge danni. I danni da ustione copiati scalano con la potenza della mutazione'))]),
    ('1.2.0.2', 'character_survivor', [('note', N(nat='fix',
        en='Mutation no longer copies the extra starting weapon choice',
        fr="La mutation ne copie plus le choix d'arme de départ supplémentaire",
        zh='异变不再复制额外初始武器选择',
        ja='変異で開始武器の追加選択がコピーされなくなった',
        ko='돌연변이가 더 이상 추가 시작 무기 선택을 복제하지 않음',
        zh_TW='異變不再複製額外初始武器選擇',
        ru='Мутация больше не копирует доп. выбор стартового оружия',
        pl='Mutacja nie kopiuje już dodatkowego wyboru broni startowej',
        es='La mutación ya no copia la elección extra de arma inicial',
        pt='A mutação não copia mais a escolha extra de arma inicial',
        de='Mutation kopiert die zusätzliche Startwaffenwahl nicht mehr',
        tr='Mutasyon artık ek başlangıç silahı seçimini kopyalamaz',
        it="La mutazione non copia più la scelta extra dell'arma iniziale"))]),
    ('1.2.0.2', 'character_time_shifter', [('note', N(nat='fix',
        en='Mutation no longer copies the shuffled waves',
        fr='La mutation ne copie plus les vagues mélangées',
        zh='异变不再复制波次乱序',
        ja='変異でウェーブシャッフルがコピーされなくなった',
        ko='돌연변이가 더 이상 웨이브 섞기를 복제하지 않음',
        zh_TW='異變不再複製波次亂序',
        ru='Мутация больше не копирует перемешивание волн',
        pl='Mutacja nie kopiuje już tasowania fal',
        es='La mutación ya no copia las oleadas mezcladas',
        pt='A mutação não copia mais as ondas embaralhadas',
        de='Mutation kopiert die gemischten Wellen nicht mehr',
        tr='Mutasyon artık karışık dalgaları kopyalamaz',
        it='La mutazione non copia più le ondate mescolate'))]),
    ('1.2.0.2', 'character_caveman', [('note', N(nat='fix',
        en='Mutation no longer copies the weapon ignition',
        fr='La mutation ne copie plus les armes enflammées',
        zh='异变不再复制点燃武器',
        ja='変異で武器の着火がコピーされなくなった',
        ko='돌연변이가 더 이상 무기 점화를 복제하지 않음',
        zh_TW='異變不再複製點燃武器',
        ru='Мутация больше не копирует поджог оружия',
        pl='Mutacja nie kopiuje już podpalania broni',
        es='La mutación ya no copia las armas incendiadas',
        pt='A mutação não copia mais as armas incendiadas',
        de='Mutation kopiert die Waffenentzündung nicht mehr',
        tr='Mutasyon artık silah tutuşturmayı kopyalamaz',
        it='La mutazione non copia più le armi incendiate'))]),
    ('1.2.0.2', 'item_baby_gecko', [('note', N(nat='fix',
        en='Mutation: no longer copied once material attraction reaches the 100% cap',
        fr="Mutation : n'est plus copié une fois l'attraction des matériaux au plafond de 100 %",
        zh='异变：材料吸引已达 100% 上限时不再复制此效果',
        ja='変異：素材吸引が上限の100%に達するとコピーされなくなった',
        ko='돌연변이: 재료 끌어당김이 상한 100%에 도달하면 더 이상 복제되지 않음',
        zh_TW='異變：材料吸引已達 100% 上限時不再複製此效果',
        ru='Мутация: больше не копируется, когда притяжение материалов достигло предела 100%',
        pl='Mutacja: nie jest kopiowany, gdy przyciąganie materiałów osiągnie limit 100%',
        es='Mutación: ya no se copia cuando la atracción de materiales llega al tope del 100%',
        pt='Mutação: não é mais copiado quando a atração de materiais chega ao limite de 100%',
        de='Mutation: wird nicht mehr kopiert, sobald die Materialanziehung das Limit von 100% erreicht',
        tr='Mutasyon: malzeme çekimi %100 sınırına ulaşınca artık kopyalanmaz',
        it="Mutazione: non viene più copiato quando l'attrazione dei materiali raggiunge il limite del 100%"))]),
    ('1.2.0.2', 'item_sifds_relic', [('note', N(nat='fix',
        en='Mutation no longer copies this effect (material attraction is already at the 100% cap)',
        fr="La mutation ne copie plus cet effet (l'attraction des matériaux est déjà au plafond de 100 %)",
        zh='异变不再复制此效果（材料吸引已是 100% 上限）',
        ja='変異でこの効果がコピーされなくなった（素材吸引はすでに上限の100%）',
        ko='돌연변이가 더 이상 이 효과를 복제하지 않음 (재료 끌어당김이 이미 상한 100%)',
        zh_TW='異變不再複製此效果（材料吸引已是 100% 上限）',
        ru='Мутация больше не копирует этот эффект (притяжение материалов уже на пределе 100%)',
        pl='Mutacja nie kopiuje już tego efektu (przyciąganie materiałów jest już na limicie 100%)',
        es='La mutación ya no copia este efecto (la atracción de materiales ya está en el tope del 100%)',
        pt='A mutação não copia mais este efeito (a atração de materiais já está no limite de 100%)',
        de='Mutation kopiert diesen Effekt nicht mehr (Materialanziehung ist bereits am Limit von 100%)',
        tr='Mutasyon artık bu efekti kopyalamaz (malzeme çekimi zaten %100 sınırında)',
        it="La mutazione non copia più questo effetto (l'attrazione dei materiali è già al limite del 100%)"))]),
    ('1.2.0.2', 'item_treasure_map', [('note', N(nat='fix',
        en='Mutation: no longer copied once the extra crate item chance reaches the 100% cap',
        fr="Mutation : n'est plus copié une fois la chance d'objet supplémentaire en caisse au plafond de 100 %",
        zh='异变：箱子额外道具几率已达 100% 上限时不再复制此效果',
        ja='変異：箱の追加アイテム確率が上限の100%に達するとコピーされなくなった',
        ko='돌연변이: 상자 추가 아이템 확률이 상한 100%에 도달하면 더 이상 복제되지 않음',
        zh_TW='異變：箱子額外道具機率已達 100% 上限時不再複製此效果',
        ru='Мутация: больше не копируется, когда шанс доп. предмета в ящике достиг предела 100%',
        pl='Mutacja: nie jest kopiowana, gdy szansa na dodatkowy przedmiot w skrzynce osiągnie limit 100%',
        es='Mutación: ya no se copia cuando la probabilidad de objeto extra en caja llega al tope del 100%',
        pt='Mutação: não é mais copiado quando a chance de item extra na caixa chega ao limite de 100%',
        de='Mutation: wird nicht mehr kopiert, sobald die Chance auf einen Zusatzgegenstand in Kisten das Limit von 100% erreicht',
        tr='Mutasyon: sandıkta ek eşya şansı %100 sınırına ulaşınca artık kopyalanmaz',
        it='Mutazione: non viene più copiata quando la probabilità di oggetto extra nelle casse raggiunge il limite del 100%'))]),
    ('1.2.0.2', 'item_snail', [('note', N(nat='fix',
        en='Mutation: no longer copied once enemy speed reaches the −75% floor',
        fr="Mutation : n'est plus copié une fois la vitesse des ennemis au plancher de −75 %",
        zh='异变：敌人速度已降至 −75% 下限时不再复制此效果',
        ja='変異：敵の速度が下限の−75%に達するとコピーされなくなった',
        ko='돌연변이: 적 속도가 하한 −75%에 도달하면 더 이상 복제되지 않음',
        zh_TW='異變：敵人速度已降至 −75% 下限時不再複製此效果',
        ru='Мутация: больше не копируется, когда скорость врагов достигла нижнего предела −75%',
        pl='Mutacja: nie jest kopiowany, gdy szybkość wrogów osiągnie dolny limit −75%',
        es='Mutación: ya no se copia cuando la velocidad enemiga llega al mínimo del −75%',
        pt='Mutação: não é mais copiado quando a velocidade inimiga chega ao mínimo de −75%',
        de='Mutation: wird nicht mehr kopiert, sobald das Gegnertempo die Untergrenze von −75% erreicht',
        tr='Mutasyon: düşman hızı −%75 alt sınırına ulaşınca artık kopyalanmaz',
        it='Mutazione: non viene più copiato quando la velocità nemica raggiunge il minimo del −75%'))]),
    ('1.2.0.5', 'character_survivor', [('note', N(nat='fix',
        en='Mutation can no longer copy "{@EFFECT_CRATE_GIVE_WEAPON}"',
        fr='La mutation ne peut plus copier « {@EFFECT_CRATE_GIVE_WEAPON} »',
        zh='异变不再能复制“{@EFFECT_CRATE_GIVE_WEAPON}”',
        ja='変異は「{@EFFECT_CRATE_GIVE_WEAPON}」をコピーできなくなった',
        ko='돌연변이가 더 이상 "{@EFFECT_CRATE_GIVE_WEAPON}"을 복제할 수 없음',
        zh_TW='異變不再能複製「{@EFFECT_CRATE_GIVE_WEAPON}」',
        ru='Мутация больше не копирует «{@EFFECT_CRATE_GIVE_WEAPON}»',
        pl='Mutacja nie kopiuje już „{@EFFECT_CRATE_GIVE_WEAPON}”',
        es='La mutación ya no puede copiar «{@EFFECT_CRATE_GIVE_WEAPON}»',
        pt='A mutação não pode mais copiar "{@EFFECT_CRATE_GIVE_WEAPON}"',
        de='Mutation kann „{@EFFECT_CRATE_GIVE_WEAPON}“ nicht mehr kopieren',
        tr='Mutasyon artık "{@EFFECT_CRATE_GIVE_WEAPON}" efektini kopyalayamaz',
        it='La mutazione non può più copiare «{@EFFECT_CRATE_GIVE_WEAPON}»'))]),
    ('1.2.0.1', 'character_survivor', [('note', N(nat='fix',
        en='Mutation can no longer copy "no weapons in the shop"',
        fr='La mutation ne peut plus copier « pas d\'armes à la boutique »',
        zh='异变不再能复制“商店里没有武器”',
        ja='変異は「ショップに武器が出ない」をコピーできなくなった',
        ko='돌연변이가 더 이상 "상점에 무기 없음"을 복제할 수 없음',
        zh_TW='異變不再能複製「商店裡沒有武器」',
        ru='Мутация больше не копирует «нет оружия в магазине»',
        pl='Mutacja nie kopiuje już „brak broni w sklepie”',
        es='La mutación ya no puede copiar «no hay armas en la tienda»',
        pt='A mutação não pode mais copiar "sem armas na loja"',
        de='Mutation kann „keine Waffen im Shop“ nicht mehr kopieren',
        tr='Mutasyon artık "mağazada silah yok" efektini kopyalayamaz',
        it='La mutazione non può più copiare «nessuna arma nel negozio»'))]),
    ('1.2.0.5', 'item_estys_couch', [('note', N(nat='fix',
        en='Mutation can no longer remove its Speed penalty',
        fr='La mutation ne peut plus retirer son malus de Vitesse',
        zh='异变不再能移除其速度负面效果',
        ja='変異で速度ペナルティを除去できなくなった',
        ko='돌연변이로 속도 페널티를 제거할 수 없음',
        zh_TW='異變不再能移除其速度負面效果',
        ru='Мутация больше не снимает штраф к скорости',
        pl='Mutacja nie usuwa już kary do szybkości',
        es='La mutación ya no puede quitar su penalización de Velocidad',
        pt='A mutação não pode mais remover a penalidade de Velocidade',
        de='Mutation kann den Tempo-Malus nicht mehr entfernen',
        tr='Mutasyon artık hız cezasını kaldıramaz',
        it='La mutazione non può più rimuovere il malus alla Velocità'))]),
    ('1.2.0.2', 'item_anvil', [('note', N(nat='fix',
        en='Mutation no longer copies this item',
        fr='La mutation ne copie plus cet objet',
        zh='异变不再复制此道具',
        ja='変異でこのアイテムがコピーされなくなった',
        ko='돌연변이가 더 이상 이 아이템을 복제하지 않음',
        zh_TW='異變不再複製此道具',
        ru='Мутация больше не копирует этот предмет',
        pl='Mutacja nie kopiuje już tego przedmiotu',
        es='La mutación ya no copia este objeto',
        pt='A mutação não copia mais este item',
        de='Mutation kopiert diesen Gegenstand nicht mehr',
        tr='Mutasyon artık bu eşyayı kopyalamaz',
        it='La mutazione non copia più questo oggetto'))]),
    ('1.2.0.2', 'item_extra_stomach', [('note', N(nat='fix',
        en='When copied onto {@ITEM_TUMOR}, it can no longer exceed its per-wave cap',
        fr='Copié sur {@ITEM_TUMOR}, il ne peut plus dépasser sa limite par vague',
        zh='复制到{@ITEM_TUMOR}上时不再突破每波上限',
        ja='{@ITEM_TUMOR}にコピーされてもウェーブごとの上限を超えなくなった',
        ko='{@ITEM_TUMOR}에 복제되어도 웨이브당 상한을 넘지 않음',
        zh_TW='複製到{@ITEM_TUMOR}上時不再突破每波上限',
        ru='Скопированный на {@ITEM_TUMOR}, больше не превышает лимит за волну',
        pl='Skopiowany na {@ITEM_TUMOR} nie przekracza już limitu na falę',
        es='Copiado en {@ITEM_TUMOR}, ya no supera su límite por oleada',
        pt='Copiado em {@ITEM_TUMOR}, não ultrapassa mais o limite por onda',
        de='Auf {@ITEM_TUMOR} kopiert, überschreitet er sein Limit pro Welle nicht mehr',
        tr='{@ITEM_TUMOR} üzerine kopyalandığında artık dalga başı sınırını aşamaz',
        it='Copiato sul {@ITEM_TUMOR}, non supera più il limite per ondata'))]),
]


# ---------------------------------------------------------------------------
# Mechanics history (resources page)
# ---------------------------------------------------------------------------
MECH_HISTORY = [
    ('1.2.0.5', [
        N(en='Item sets: new {@STAT_CURSE} toggle keeps Abyssal Terrors content without curses. When off: characters disabled: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; items disabled: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; weapons disabled: {@WEAPON_CLASS_NAVAL}; {@SEA_PIG_NAME}s no longer spawn',
          fr="Ensembles d'objets : nouvel interrupteur {@STAT_CURSE} pour garder le contenu d'Abyssal Terrors sans malédictions. Désactivé : personnages retirés : {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR} ; objets retirés : {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE} ; armes retirées : {@WEAPON_CLASS_NAVAL} ; plus de {@SEA_PIG_NAME}",
          zh='物品套组：新增{@STAT_CURSE}开关，可保留深海魔怪内容但关闭诅咒。关闭后禁用角色：{@CHARACTER_CREATURE}、{@CHARACTER_ROMANTIC}、{@CHARACTER_SAILOR}；禁用道具：{@ITEM_BARNACLE}、{@ITEM_BLACK_FLAG}、{@ITEM_CORRUPTED_SHARD}、{@ITEM_FISH_HOOK}、{@ITEM_KRAKENS_EYE}；禁用武器：{@WEAPON_CLASS_NAVAL}类；{@SEA_PIG_NAME}不再生成',
          ja='アイテムセット：Abyssal Terrorsの内容を残したまま呪いを無効にできる{@STAT_CURSE}スイッチを追加。オフ時の無効キャラクター：{@CHARACTER_CREATURE}・{@CHARACTER_ROMANTIC}・{@CHARACTER_SAILOR}。無効アイテム：{@ITEM_BARNACLE}・{@ITEM_BLACK_FLAG}・{@ITEM_CORRUPTED_SHARD}・{@ITEM_FISH_HOOK}・{@ITEM_KRAKENS_EYE}。無効武器：{@WEAPON_CLASS_NAVAL}。{@SEA_PIG_NAME}が出現しない',
          ko='아이템 세트: Abyssal Terrors 콘텐츠는 유지하고 저주만 끄는 {@STAT_CURSE} 스위치 추가. 끄면 비활성 캐릭터: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; 비활성 아이템: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; 비활성 무기: {@WEAPON_CLASS_NAVAL}; {@SEA_PIG_NAME} 미등장',
          zh_TW='物品套組：新增{@STAT_CURSE}開關，可保留深海魔怪內容但關閉詛咒。關閉後禁用角色：{@CHARACTER_CREATURE}、{@CHARACTER_ROMANTIC}、{@CHARACTER_SAILOR}；禁用道具：{@ITEM_BARNACLE}、{@ITEM_BLACK_FLAG}、{@ITEM_CORRUPTED_SHARD}、{@ITEM_FISH_HOOK}、{@ITEM_KRAKENS_EYE}；禁用武器：{@WEAPON_CLASS_NAVAL}類；{@SEA_PIG_NAME}不再生成',
          ru='Наборы предметов: новый переключатель «{@STAT_CURSE}» оставляет контент Abyssal Terrors без проклятий. Если выключен, отключены персонажи: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; предметы: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; оружие: «{@WEAPON_CLASS_NAVAL}»; {@SEA_PIG_NAME} не появляется',
          pl='Zestawy przedmiotów: nowy przełącznik {@STAT_CURSE} zachowuje zawartość Abyssal Terrors bez klątw. Po wyłączeniu wyłączone postacie: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; przedmioty: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; bronie: {@WEAPON_CLASS_NAVAL}; {@SEA_PIG_NAME} się nie pojawia',
          es='Conjuntos de objetos: nuevo interruptor de {@STAT_CURSE} para mantener el contenido de Abyssal Terrors sin maldiciones. Desactivado: personajes deshabilitados: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; objetos: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; armas: {@WEAPON_CLASS_NAVAL}; no aparece el {@SEA_PIG_NAME}',
          pt='Conjuntos de itens: novo interruptor de {@STAT_CURSE} mantém o conteúdo de Abyssal Terrors sem maldições. Desligado: personagens desativados: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; itens: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; armas: {@WEAPON_CLASS_NAVAL}; o {@SEA_PIG_NAME} não aparece mais',
          de='Gegenstandssets: neuer {@STAT_CURSE}-Schalter behält Abyssal-Terrors-Inhalte ohne Flüche. Aus: deaktivierte Charaktere: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; Gegenstände: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; Waffen: {@WEAPON_CLASS_NAVAL}; keine {@SEA_PIG_NAME} mehr',
          tr='Eşya setleri: Abyssal Terrors içeriğini lanetler olmadan tutan yeni {@STAT_CURSE} anahtarı. Kapalıyken devre dışı karakterler: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; eşyalar: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; silahlar: {@WEAPON_CLASS_NAVAL}; {@SEA_PIG_NAME} çıkmaz',
          it="Set di oggetti: nuovo interruttore {@STAT_CURSE} per tenere i contenuti di Abyssal Terrors senza maledizioni. Se spento, personaggi disattivati: {@CHARACTER_CREATURE}, {@CHARACTER_ROMANTIC}, {@CHARACTER_SAILOR}; oggetti: {@ITEM_BARNACLE}, {@ITEM_BLACK_FLAG}, {@ITEM_CORRUPTED_SHARD}, {@ITEM_FISH_HOOK}, {@ITEM_KRAKENS_EYE}; armi: {@WEAPON_CLASS_NAVAL}; il {@SEA_PIG_NAME} non compare più"),
        N(en='Item sets: new {@STAT_EVOLUTION} toggle keeps Primal Dread content without evolution. When off: characters disabled: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; items disabled: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; enemies no longer evolve',
          fr="Ensembles d'objets : nouvel interrupteur {@STAT_EVOLUTION} pour garder le contenu de Primal Dread sans évolution. Désactivé : personnages retirés : {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT} ; objets retirés : {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS} ; les ennemis n'évoluent plus",
          zh='物品套组：新增{@STAT_EVOLUTION}开关，可保留史前惧兽内容但关闭进化。关闭后禁用角色：{@CHARACTER_DROID}、{@CHARACTER_MAD_SCIENTIST}、{@CHARACTER_VARIANT}；禁用道具：{@ITEM_EXOTHERMIC_REACTION}、{@ITEM_FLARE}、{@ITEM_VIRUS}；敌人不再进化',
          ja='アイテムセット：Primal Dreadの内容を残したまま進化を無効にできる{@STAT_EVOLUTION}スイッチを追加。オフ時の無効キャラクター：{@CHARACTER_DROID}・{@CHARACTER_MAD_SCIENTIST}・{@CHARACTER_VARIANT}。無効アイテム：{@ITEM_EXOTHERMIC_REACTION}・{@ITEM_FLARE}・{@ITEM_VIRUS}。敵が進化しない',
          ko='아이템 세트: Primal Dread 콘텐츠는 유지하고 진화만 끄는 {@STAT_EVOLUTION} 스위치 추가. 끄면 비활성 캐릭터: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; 비활성 아이템: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; 적이 진화하지 않음',
          zh_TW='物品套組：新增{@STAT_EVOLUTION}開關，可保留史前惧獸內容但關閉進化。關閉後禁用角色：{@CHARACTER_DROID}、{@CHARACTER_MAD_SCIENTIST}、{@CHARACTER_VARIANT}；禁用道具：{@ITEM_EXOTHERMIC_REACTION}、{@ITEM_FLARE}、{@ITEM_VIRUS}；敵人不再進化',
          ru='Наборы предметов: новый переключатель «{@STAT_EVOLUTION}» оставляет контент Primal Dread без эволюции. Если выключен, отключены персонажи: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; предметы: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; враги не эволюционируют',
          pl='Zestawy przedmiotów: nowy przełącznik {@STAT_EVOLUTION} zachowuje zawartość Primal Dread bez ewolucji. Po wyłączeniu wyłączone postacie: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; przedmioty: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; wrogowie nie ewoluują',
          es='Conjuntos de objetos: nuevo interruptor de {@STAT_EVOLUTION} para mantener el contenido de Primal Dread sin evolución. Desactivado: personajes deshabilitados: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; objetos: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; los enemigos no evolucionan',
          pt='Conjuntos de itens: novo interruptor de {@STAT_EVOLUTION} mantém o conteúdo de Primal Dread sem evolução. Desligado: personagens desativados: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; itens: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; inimigos não evoluem',
          de='Gegenstandssets: neuer {@STAT_EVOLUTION}-Schalter behält Primal-Dread-Inhalte ohne Evolution. Aus: deaktivierte Charaktere: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; Gegenstände: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; Gegner entwickeln sich nicht',
          tr='Eşya setleri: Primal Dread içeriğini evrim olmadan tutan yeni {@STAT_EVOLUTION} anahtarı. Kapalıyken devre dışı karakterler: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; eşyalar: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; düşmanlar evrimleşmez',
          it="Set di oggetti: nuovo interruttore {@STAT_EVOLUTION} per tenere i contenuti di Primal Dread senza evoluzione. Se spento, personaggi disattivati: {@CHARACTER_DROID}, {@CHARACTER_MAD_SCIENTIST}, {@CHARACTER_VARIANT}; oggetti: {@ITEM_EXOTHERMIC_REACTION}, {@ITEM_FLARE}, {@ITEM_VIRUS}; i nemici non evolvono"),
        N(nat='fix', en='Mutation: when two copied explosion effects are merged and one has no damage of its own (e.g. {@ITEM_SPICY_SAUCE}), their chances add up (max 100%)',
          fr="Mutation : quand deux effets d'explosion copiés fusionnent et que l'un n'a pas de dégâts propres (ex. {@ITEM_SPICY_SAUCE}), leurs chances s'additionnent (max 100 %)",
          zh='异变：合并两条复制的爆炸效果时，若其中一条没有自身伤害（如{@ITEM_SPICY_SAUCE}），触发几率直接累加（最高100%）',
          ja='変異：コピーした爆発効果を2つ統合する際、片方に固有ダメージがない（{@ITEM_SPICY_SAUCE}など）と確率が加算される（最大100%）',
          ko='돌연변이: 복제된 폭발 효과 두 개를 합칠 때 한쪽에 자체 대미지가 없으면({@ITEM_SPICY_SAUCE} 등) 확률이 합산됨 (최대 100%)',
          zh_TW='異變：合併兩條複製的爆炸效果時，若其中一條沒有自身傷害（如{@ITEM_SPICY_SAUCE}），觸發機率直接累加（最高100%）',
          ru='Мутация: при слиянии двух скопированных эффектов взрыва, если у одного нет своего урона (напр. {@ITEM_SPICY_SAUCE}), шансы складываются (макс. 100%)',
          pl='Mutacja: przy łączeniu dwóch skopiowanych efektów wybuchu, gdy jeden nie ma własnych obrażeń (np. {@ITEM_SPICY_SAUCE}), szanse się sumują (maks. 100%)',
          es='Mutación: al fusionar dos efectos de explosión copiados, si uno no tiene daño propio (p. ej. {@ITEM_SPICY_SAUCE}), sus probabilidades se suman (máx. 100%)',
          pt='Mutação: ao juntar dois efeitos de explosão copiados, se um não tem dano próprio (ex.: {@ITEM_SPICY_SAUCE}), as chances se somam (máx. 100%)',
          de='Mutation: Werden zwei kopierte Explosionseffekte zusammengeführt und hat einer keinen eigenen Schaden (z. B. {@ITEM_SPICY_SAUCE}), addieren sich die Chancen (max. 100%)',
          tr='Mutasyon: kopyalanan iki patlama efekti birleşirken birinin kendi hasarı yoksa (örn. {@ITEM_SPICY_SAUCE}) şansları toplanır (en fazla %100)',
          it="Mutazione: quando due effetti di esplosione copiati si uniscono e uno non ha danni propri (es. {@ITEM_SPICY_SAUCE}), le probabilità si sommano (max 100%)"),
    ]),
    ('1.2.0.4', [
        N(nat='buff', en='{@MECA_PARTS_CONSUMABLE}: drop chance 1.5% → 2.5%',
          fr='{@MECA_PARTS_CONSUMABLE} : chance de butin 1,5 % → 2,5 %',
          zh='{@MECA_PARTS_CONSUMABLE}：掉落几率 1.5% → 2.5%',
          ja='{@MECA_PARTS_CONSUMABLE}：ドロップ率 1.5% → 2.5%',
          ko='{@MECA_PARTS_CONSUMABLE}: 드롭 확률 1.5% → 2.5%',
          zh_TW='{@MECA_PARTS_CONSUMABLE}：掉落機率 1.5% → 2.5%',
          ru='{@MECA_PARTS_CONSUMABLE}: шанс выпадения 1,5% → 2,5%',
          pl='{@MECA_PARTS_CONSUMABLE}: szansa na upuszczenie 1,5% → 2,5%',
          es='{@MECA_PARTS_CONSUMABLE}: probabilidad de soltarse 1,5% → 2,5%',
          pt='{@MECA_PARTS_CONSUMABLE}: chance de queda 1,5% → 2,5%',
          de='{@MECA_PARTS_CONSUMABLE}: Dropchance 1,5% → 2,5%',
          tr='{@MECA_PARTS_CONSUMABLE}: düşme şansı %1,5 → %2,5',
          it='{@MECA_PARTS_CONSUMABLE}: probabilità di rilascio 1,5% → 2,5%'),
        N(nat='nerf', en='Mutation: {@STAT_EVOLUTION} needed for 100% copy strength 100 → 130; for 70% strength and for copying pets, structures and other special effects 40 → 58',
          fr='Mutation : {@STAT_EVOLUTION} requise pour 100 % de puissance de copie 100 → 130 ; pour 70 % de puissance et la copie des familiers, structures et autres effets spéciaux 40 → 58',
          zh='异变：复制效果 100% 强度阈值：100 → 130，70% 强度和复制宠物、构筑物等特殊效果阈值：40 → 58',
          ja='変異：コピー強度100%に必要な{@STAT_EVOLUTION} 100 → 130。強度70%とペット・建造物などの特殊効果のコピーに必要な値 40 → 58',
          ko='돌연변이: 복제 강도 100%에 필요한 {@STAT_EVOLUTION} 100 → 130; 강도 70% 및 펫·구조물 등 특수 효과 복제에 필요한 값 40 → 58',
          zh_TW='異變：複製效果 100% 強度閾值：100 → 130，70% 強度和複製寵物、構築物等特殊效果閾值：40 → 58',
          ru='Мутация: {@STAT_EVOLUTION} для 100% силы копии 100 → 130; для 70% силы и копирования питомцев, построек и других особых эффектов 40 → 58',
          pl='Mutacja: {@STAT_EVOLUTION} potrzebna do 100% siły kopii 100 → 130; do 70% siły i kopiowania zwierzaków, konstrukcji i innych efektów specjalnych 40 → 58',
          es='Mutación: {@STAT_EVOLUTION} necesaria para el 100% de potencia de copia 100 → 130; para el 70% y para copiar mascotas, estructuras y otros efectos especiales 40 → 58',
          pt='Mutação: {@STAT_EVOLUTION} necessária para 100% de força da cópia 100 → 130; para 70% e para copiar mascotes, estruturas e outros efeitos especiais 40 → 58',
          de='Mutation: {@STAT_EVOLUTION} für 100% Kopierstärke 100 → 130; für 70% Stärke und das Kopieren von Haustieren, Bauwerken und anderen Spezialeffekten 40 → 58',
          tr='Mutasyon: %100 kopya gücü için gereken {@STAT_EVOLUTION} 100 → 130; %70 güç ve evcil hayvan, yapı gibi özel efektleri kopyalamak için 40 → 58',
          it='Mutazione: {@STAT_EVOLUTION} necessaria per il 100% di potenza della copia 100 → 130; per il 70% e per copiare animali, strutture e altri effetti speciali 40 → 58'),
        N(nat='nerf', en='Evolution: bosses always evolve when the players\' total {@STAT_EVOLUTION} is above 30 or below −30',
          fr='Évolution : les boss évoluent toujours quand la {@STAT_EVOLUTION} totale des joueurs dépasse 30 ou est inférieure à −30',
          zh='进化：当玩家的{@STAT_EVOLUTION}总和高于 30 或低于 −30 时，头目必定进化',
          ja='進化：プレイヤーの{@STAT_EVOLUTION}合計が30を超えるか−30未満のとき、ボスは必ず進化する',
          ko='진화: 플레이어의 {@STAT_EVOLUTION} 합계가 30 초과 또는 −30 미만이면 보스가 반드시 진화함',
          zh_TW='進化：當玩家的{@STAT_EVOLUTION}總和高於 30 或低於 −30 時，頭目必定進化',
          ru='Эволюция: боссы всегда эволюционируют, если суммарная {@STAT_EVOLUTION} игроков выше 30 или ниже −30',
          pl='Ewolucja: bossowie zawsze ewoluują, gdy łączna {@STAT_EVOLUTION} graczy przekracza 30 lub jest poniżej −30',
          es='Evolución: los jefes siempre evolucionan cuando la {@STAT_EVOLUTION} total de los jugadores supera 30 o es inferior a −30',
          pt='Evolução: os chefes sempre evoluem quando a {@STAT_EVOLUTION} total dos jogadores passa de 30 ou fica abaixo de −30',
          de='Evolution: Bosse entwickeln sich immer, wenn die gesamte {@STAT_EVOLUTION} der Spieler über 30 oder unter −30 liegt',
          tr='Evrim: oyuncuların toplam {@STAT_EVOLUTION} değeri 30\'un üstünde veya −30\'un altındaysa bosslar her zaman evrimleşir',
          it="Evoluzione: i boss evolvono sempre quando l'{@STAT_EVOLUTION} totale dei giocatori supera 30 o è sotto −30"),
        N(nat='fix', en='Shop: banning a locked item also unlocks it (it used to keep coming back after every reroll)',
          fr='Boutique : bannir un objet verrouillé le déverrouille aussi (il revenait après chaque relance)',
          zh='商店：禁用已锁定的物品时会自动解锁（以前会在之后每次刷新时反复出现）',
          ja='ショップ：ロック中のアイテムを禁止するとロックも解除される（以前はリロールのたびに再登場していた）',
          ko='상점: 잠긴 아이템을 금지하면 잠금도 해제됨 (이전에는 새로고침할 때마다 다시 등장)',
          zh_TW='商店：禁用已鎖定的物品時會自動解鎖（以前會在之後每次刷新時反覆出現）',
          ru='Магазин: запрет заблокированного предмета теперь снимает блокировку (раньше он появлялся после каждого обновления)',
          pl='Sklep: zbanowanie zablokowanego przedmiotu odblokowuje go (wcześniej wracał po każdym odświeżeniu)',
          es='Tienda: vetar un objeto bloqueado también lo desbloquea (antes volvía tras cada renovación)',
          pt='Loja: banir um item travado também o destrava (antes ele voltava a cada atualização)',
          de='Shop: Das Bannen eines gesperrten Gegenstands entsperrt ihn auch (vorher kam er nach jedem Reroll wieder)',
          tr='Mağaza: kilitli bir eşyayı yasaklamak kilidini de açar (önceden her yenilemede geri geliyordu)',
          it='Negozio: bandire un oggetto bloccato lo sblocca anche (prima tornava a ogni rinnovo)'),
        N(nat='fix', en='Shop: when a tier\'s pool runs out, the shop lifts tag restrictions, then item limits, then the tier restriction. Banned items are only a last resort',
          fr='Boutique : quand la réserve d\'un rang est épuisée, la boutique lève les restrictions d\'étiquettes, puis les limites d\'objets, puis celle de rang. Les objets bannis ne servent qu\'en dernier recours',
          zh='商店：某一级别的物品池耗尽时，依次解除标签限制、持有上限和级别限制。已禁用的物品只作为最后的备选',
          ja='ショップ：あるランクのプールが尽きると、タグ制限→所持上限→ランク制限の順に解除される。禁止アイテムは最後の手段としてのみ出る',
          ko='상점: 한 등급의 풀이 고갈되면 태그 제한, 보유 한도, 등급 제한 순으로 해제됨. 금지한 아이템은 최후의 수단으로만 등장',
          zh_TW='商店：某一級別的物品池耗盡時，依次解除標籤限制、持有上限和級別限制。已禁用的物品只作為最後的備選',
          ru='Магазин: если пул уровня исчерпан, снимаются ограничения по тегам, затем лимиты предметов, затем ограничение уровня. Запрещённые предметы — только в крайнем случае',
          pl='Sklep: gdy pula poziomu się wyczerpie, sklep znosi ograniczenia tagów, potem limity przedmiotów, potem ograniczenie poziomu. Zbanowane przedmioty to ostateczność',
          es='Tienda: cuando se agota la reserva de un nivel, se quitan las restricciones de etiquetas, luego los límites de objetos y luego la de nivel. Los objetos vetados solo como último recurso',
          pt='Loja: quando o grupo de um nível se esgota, a loja remove as restrições de etiquetas, depois os limites de itens e depois a de nível. Itens banidos só como último recurso',
          de='Shop: Ist der Pool einer Stufe erschöpft, fallen erst Tag-Beschränkungen, dann Gegenstandslimits, dann die Stufenbeschränkung weg. Gebannte Gegenstände nur als letzte Option',
          tr='Mağaza: bir seviyenin havuzu bitince sırasıyla etiket kısıtları, eşya limitleri ve seviye kısıtı kaldırılır. Yasaklı eşyalar yalnızca son çare',
          it='Negozio: quando la riserva di un livello si esaurisce, si tolgono i vincoli sui tag, poi i limiti degli oggetti, poi il vincolo di livello. Gli oggetti banditi solo come ultima risorsa'),
    ]),
    ('1.2.0.2', [
        N(en='Ban: you get 1 ban token every 4 waves, up to wave 20',
          fr='Bannissement : 1 jeton de bannissement toutes les 4 vagues, jusqu\'à la vague 20',
          zh='禁用：每经过 4 波获得 1 枚禁用代币，直到第 20 波',
          ja='禁止：4ウェーブごとに禁止トークンを1枚獲得（ウェーブ20まで）',
          ko='금지: 4웨이브마다 금지 토큰 1개 획득 (20웨이브까지)',
          zh_TW='禁用：每經過 4 波獲得 1 枚禁用代幣，直到第 20 波',
          ru='Запрет: 1 жетон запрета каждые 4 волны, до 20-й волны',
          pl='Ban: 1 żeton bana co 4 fale, do fali 20',
          es='Veto: 1 ficha de veto cada 4 oleadas, hasta la oleada 20',
          pt='Banimento: 1 ficha de banimento a cada 4 ondas, até a onda 20',
          de='Bann: alle 4 Wellen 1 Bann-Marke, bis Welle 20',
          tr='Yasaklama: 20. dalgaya kadar her 4 dalgada 1 yasaklama jetonu',
          it='Bando: 1 gettone di bando ogni 4 ondate, fino all\'ondata 20'),
        N(nat='buff', en='Mutation: {@STAT_EVOLUTION} needed for 100% copy strength 150 → 100; for 70% strength and for copying pets, structures and other special effects 67 → 40',
          fr='Mutation : {@STAT_EVOLUTION} requise pour 100 % de puissance de copie 150 → 100 ; pour 70 % de puissance et la copie des familiers, structures et autres effets spéciaux 67 → 40',
          zh='异变：复制效果 100% 强度阈值：150 → 100，70% 强度和复制宠物、构筑物等特殊效果阈值：67 → 40',
          ja='変異：コピー強度100%に必要な{@STAT_EVOLUTION} 150 → 100。強度70%とペット・建造物などの特殊効果のコピーに必要な値 67 → 40',
          ko='돌연변이: 복제 강도 100%에 필요한 {@STAT_EVOLUTION} 150 → 100; 강도 70% 및 펫·구조물 등 특수 효과 복제에 필요한 값 67 → 40',
          zh_TW='異變：複製效果 100% 強度閾值：150 → 100，70% 強度和複製寵物、構築物等特殊效果閾值：67 → 40',
          ru='Мутация: {@STAT_EVOLUTION} для 100% силы копии 150 → 100; для 70% силы и копирования питомцев, построек и других особых эффектов 67 → 40',
          pl='Mutacja: {@STAT_EVOLUTION} potrzebna do 100% siły kopii 150 → 100; do 70% siły i kopiowania zwierzaków, konstrukcji i innych efektów specjalnych 67 → 40',
          es='Mutación: {@STAT_EVOLUTION} necesaria para el 100% de potencia de copia 150 → 100; para el 70% y para copiar mascotas, estructuras y otros efectos especiales 67 → 40',
          pt='Mutação: {@STAT_EVOLUTION} necessária para 100% de força da cópia 150 → 100; para 70% e para copiar mascotes, estruturas e outros efeitos especiais 67 → 40',
          de='Mutation: {@STAT_EVOLUTION} für 100% Kopierstärke 150 → 100; für 70% Stärke und das Kopieren von Haustieren, Bauwerken und anderen Spezialeffekten 67 → 40',
          tr='Mutasyon: %100 kopya gücü için gereken {@STAT_EVOLUTION} 150 → 100; %70 güç ve evcil hayvan, yapı gibi özel efektleri kopyalamak için 67 → 40',
          it='Mutazione: {@STAT_EVOLUTION} necessaria per il 100% di potenza della copia 150 → 100; per il 70% e per copiare animali, strutture e altri effetti speciali 67 → 40'),
        N(nat='nerf', en='{@MECA_PARTS_CONSUMABLE}: drop chance 2% → 1.5%',
          fr='{@MECA_PARTS_CONSUMABLE} : chance de butin 2 % → 1,5 %',
          zh='{@MECA_PARTS_CONSUMABLE}：掉落几率 2% → 1.5%',
          ja='{@MECA_PARTS_CONSUMABLE}：ドロップ率 2% → 1.5%',
          ko='{@MECA_PARTS_CONSUMABLE}: 드롭 확률 2% → 1.5%',
          zh_TW='{@MECA_PARTS_CONSUMABLE}：掉落機率 2% → 1.5%',
          ru='{@MECA_PARTS_CONSUMABLE}: шанс выпадения 2% → 1,5%',
          pl='{@MECA_PARTS_CONSUMABLE}: szansa na upuszczenie 2% → 1,5%',
          es='{@MECA_PARTS_CONSUMABLE}: probabilidad de soltarse 2% → 1,5%',
          pt='{@MECA_PARTS_CONSUMABLE}: chance de queda 2% → 1,5%',
          de='{@MECA_PARTS_CONSUMABLE}: Dropchance 2% → 1,5%',
          tr='{@MECA_PARTS_CONSUMABLE}: düşme şansı %2 → %1,5',
          it='{@MECA_PARTS_CONSUMABLE}: probabilità di rilascio 2% → 1,5%'),
        N(nat='nerf', en='Mechanizing a weapon: damage bonus per mecha power 5% → 3% (8 times: +180% → +108%), and no extra piercing or bounce anymore',
          fr='Mécanisation d\'une arme : bonus de dégâts par puissance méca 5 % → 3 % (8 fois : +180 % → +108 %), sans perforation ni rebond supplémentaires',
          zh='武器机械化：每点机械强度的伤害加成 5% → 3%（机械化8次时 +180% → +108%），不再额外提供穿透或弹射',
          ja='武器のメカ化：メカ強度1あたりのダメージボーナス 5% → 3%（8回で +180% → +108%）、追加の貫通・跳弾はなくなった',
          ko='무기 기계화: 기계 강도당 대미지 보너스 5% → 3% (8회 시 +180% → +108%), 추가 관통·튕김 없음',
          zh_TW='武器機械化：每點機械強度的傷害加成 5% → 3%（機械化8次時 +180% → +108%），不再額外提供穿透或彈射',
          ru='Механизация оружия: бонус урона за единицу мехасилы 5% → 3% (8 раз: +180% → +108%), без дополнительного пробивания и рикошета',
          pl='Mechanizacja broni: premia do obrażeń za punkt mocy mecha 5% → 3% (8 razy: +180% → +108%), bez dodatkowego przebicia i odbić',
          es='Mecanizar un arma: bonificación de daño por poder meca 5% → 3% (8 veces: +180% → +108%), sin perforación ni rebote extra',
          pt='Mecanizar uma arma: bônus de dano por poder meca 5% → 3% (8 vezes: +180% → +108%), sem perfuração nem ricochete extra',
          de='Waffe mechanisieren: Schadensbonus pro Mecha-Stärke 5% → 3% (8-mal: +180% → +108%), kein zusätzliches Durchdringen oder Abprallen mehr',
          tr='Silah mekanizasyonu: mekanik güç başına hasar bonusu %5 → %3 (8 kez: +%180 → +%108), artık ek delme veya sekme yok',
          it='Meccanizzare un\'arma: bonus ai danni per potenza meca 5% → 3% (8 volte: +180% → +108%), niente più perforazione o rimbalzo extra'),
        N(nat='nerf', en='Mechanizing a weapon: stat options are lower; they reach the tier IV values at level 8 (was 4) and stop growing after that, while the cost keeps rising',
          fr='Mécanisation d\'une arme : options de stats plus faibles ; elles atteignent les valeurs de rang IV au niveau 8 (avant 4) puis ne progressent plus, alors que le coût continue d\'augmenter',
          zh='武器机械化：可选属性数值下调，强化到8级时才达到IV级品质的数值（原为4级），之后不再增长；费用仍会继续增加',
          ja='武器のメカ化：選べるステータスの値が下がり、ランクIVの値に達するのはレベル8（以前は4）で、その後は伸びない。費用は上がり続ける',
          ko='무기 기계화: 선택 가능한 능력치 수치 하향. 레벨 8(이전 4)에서 IV 등급 수치에 도달하고 이후 증가하지 않음. 비용은 계속 증가',
          zh_TW='武器機械化：可選屬性數值下調，強化到8級時才達到IV級品質的數值（原為4級），之後不再增長；費用仍會繼續增加',
          ru='Механизация оружия: значения характеристик на выбор снижены; уровня IV они достигают на 8-м уровне (было 4) и дальше не растут, а цена продолжает расти',
          pl='Mechanizacja broni: niższe wartości statystyk do wyboru; wartości poziomu IV osiągają na poziomie 8 (wcześniej 4) i potem nie rosną, a koszt dalej rośnie',
          es='Mecanizar un arma: las opciones de estadísticas son menores; alcanzan los valores de nivel IV en el nivel 8 (antes 4) y luego dejan de crecer, mientras el coste sigue subiendo',
          pt='Mecanizar uma arma: opções de atributos menores; atingem os valores de nível IV no nível 8 (antes 4) e depois param de crescer, enquanto o custo continua subindo',
          de='Waffe mechanisieren: niedrigere Werteoptionen; sie erreichen die Werte von Stufe IV erst auf Level 8 (vorher 4) und wachsen danach nicht mehr, die Kosten steigen weiter',
          tr='Silah mekanizasyonu: seçilebilir stat değerleri düşürüldü; IV seviyesi değerlerine 8. seviyede (önceden 4) ulaşır ve sonra artmaz, maliyet ise artmaya devam eder',
          it='Meccanizzare un\'arma: opzioni di statistiche più basse; raggiungono i valori di livello IV al livello 8 (prima 4) e poi non crescono più, mentre il costo continua a salire'),
        N(nat='rework', en='{@MUTATION_CONSUMABLE_FRUIT}: drop chance 3% → 4%; from wave 30 it drops by 1% every 10 waves (min 1%)',
          fr='{@MUTATION_CONSUMABLE_FRUIT} : chance de butin 3 % → 4 % ; dès la vague 30, −1 % toutes les 10 vagues (min 1 %)',
          zh='{@MUTATION_CONSUMABLE_FRUIT}：掉落几率 3% → 4%；第 30 波起每 10 波降低 1%，最低 1%',
          ja='{@MUTATION_CONSUMABLE_FRUIT}：ドロップ率 3% → 4%。ウェーブ30から10ウェーブごとに1%下がる（最低1%）',
          ko='{@MUTATION_CONSUMABLE_FRUIT}: 드롭 확률 3% → 4%; 30웨이브부터 10웨이브마다 1% 감소 (최소 1%)',
          zh_TW='{@MUTATION_CONSUMABLE_FRUIT}：掉落機率 3% → 4%；第 30 波起每 10 波降低 1%，最低 1%',
          ru='{@MUTATION_CONSUMABLE_FRUIT}: шанс выпадения 3% → 4%; с 30-й волны снижается на 1% каждые 10 волн (мин. 1%)',
          pl='{@MUTATION_CONSUMABLE_FRUIT}: szansa na upuszczenie 3% → 4%; od fali 30 spada o 1% co 10 fal (min. 1%)',
          es='{@MUTATION_CONSUMABLE_FRUIT}: probabilidad de soltarse 3% → 4%; desde la oleada 30 baja un 1% cada 10 oleadas (mín. 1%)',
          pt='{@MUTATION_CONSUMABLE_FRUIT}: chance de queda 3% → 4%; a partir da onda 30 cai 1% a cada 10 ondas (mín. 1%)',
          de='{@MUTATION_CONSUMABLE_FRUIT}: Dropchance 3% → 4%; ab Welle 30 sinkt sie alle 10 Wellen um 1% (min. 1%)',
          tr='{@MUTATION_CONSUMABLE_FRUIT}: düşme şansı %3 → %4; 30. dalgadan itibaren her 10 dalgada %1 azalır (en az %1)',
          it='{@MUTATION_CONSUMABLE_FRUIT}: probabilità di rilascio 3% → 4%; dall\'ondata 30 cala dell\'1% ogni 10 ondate (min 1%)'),
        N(nat='rework', en='Mutation: the −1 {@STAT_EVOLUTION} from each mutation now goes to {@ITEM_TUMOR}, which shows the mutation count. An item only becomes mutated when a negative effect is removed from it',
          fr='Mutation : le −1 en {@STAT_EVOLUTION} de chaque mutation va désormais sur {@ITEM_TUMOR}, qui affiche le nombre de mutations. Un objet ne devient muté que si un effet négatif lui est retiré',
          zh='异变：每次异变的−1{@STAT_EVOLUTION}统一计入{@ITEM_TUMOR}，{@ITEM_TUMOR}会显示累计异变次数。道具只有在被移除负面效果时才会变为异变道具',
          ja='変異：変異ごとの{@STAT_EVOLUTION}−1は{@ITEM_TUMOR}にまとめて計上され、{@ITEM_TUMOR}に変異回数が表示される。アイテムはマイナス効果が除去されたときだけ変異アイテムになる',
          ko='돌연변이: 돌연변이마다의 {@STAT_EVOLUTION} −1이 {@ITEM_TUMOR}에 합산되고, {@ITEM_TUMOR}에 돌연변이 횟수가 표시됨. 아이템은 부정적 효과가 제거될 때만 돌연변이 아이템이 됨',
          zh_TW='異變：每次異變的−1{@STAT_EVOLUTION}統一計入{@ITEM_TUMOR}，{@ITEM_TUMOR}會顯示累計異變次數。道具只有在被移除負面效果時才會變為異變道具',
          ru='Мутация: −1 к {@STAT_EVOLUTION} за каждую мутацию теперь записывается на {@ITEM_TUMOR}, которая показывает число мутаций. Предмет становится мутировавшим, только если с него снят негативный эффект',
          pl='Mutacja: −1 {@STAT_EVOLUTION} za każdą mutację trafia teraz do {@ITEM_TUMOR}, który pokazuje liczbę mutacji. Przedmiot staje się zmutowany tylko po usunięciu z niego negatywnego efektu',
          es='Mutación: el −1 de {@STAT_EVOLUTION} de cada mutación va ahora a {@ITEM_TUMOR}, que muestra el número de mutaciones. Un objeto solo pasa a estar mutado si se le quita un efecto negativo',
          pt='Mutação: o −1 de {@STAT_EVOLUTION} de cada mutação agora vai para {@ITEM_TUMOR}, que mostra o número de mutações. Um item só fica mutado quando um efeito negativo é removido dele',
          de='Mutation: Die −1 {@STAT_EVOLUTION} jeder Mutation wird jetzt {@ITEM_TUMOR} zugerechnet, der die Anzahl der Mutationen zeigt. Ein Gegenstand wird nur mutiert, wenn ihm ein negativer Effekt entfernt wird',
          tr='Mutasyon: her mutasyonun −1 {@STAT_EVOLUTION} değeri artık {@ITEM_TUMOR} üzerinde toplanır ve {@ITEM_TUMOR} mutasyon sayısını gösterir. Bir eşya yalnızca negatif efekti kaldırıldığında mutasyonlu olur',
          it='Mutazione: il −1 di {@STAT_EVOLUTION} di ogni mutazione ora va al {@ITEM_TUMOR}, che mostra il numero di mutazioni. Un oggetto diventa mutato solo quando gli viene rimosso un effetto negativo'),
        N(nat='fix', en='Mutation: copied explosion chances are rounded up to a whole percent',
          fr='Mutation : les chances d\'explosion copiées sont arrondies au pourcentage entier supérieur',
          zh='异变：复制的爆炸几率向上取整到整数百分比',
          ja='変異：コピーされた爆発確率は整数％に切り上げられる',
          ko='돌연변이: 복제된 폭발 확률은 정수 %로 올림',
          zh_TW='異變：複製的爆炸機率向上取整到整數百分比',
          ru='Мутация: скопированные шансы взрыва округляются вверх до целого процента',
          pl='Mutacja: skopiowane szanse na wybuch są zaokrąglane w górę do pełnego procenta',
          es='Mutación: las probabilidades de explosión copiadas se redondean hacia arriba a un porcentaje entero',
          pt='Mutação: as chances de explosão copiadas são arredondadas para cima até um percentual inteiro',
          de='Mutation: Kopierte Explosionschancen werden auf ganze Prozent aufgerundet',
          tr='Mutasyon: kopyalanan patlama şansları tam yüzdeye yukarı yuvarlanır',
          it='Mutazione: le probabilità di esplosione copiate sono arrotondate per eccesso al punto percentuale intero'),
    ]),
    ('1.2.0.1', [
        N(nat='buff', en='{@MUTATION_CONSUMABLE_FRUIT}: base drop chance from mutated enemies 2% → 3%',
          fr='{@MUTATION_CONSUMABLE_FRUIT} : chance de butin de base des ennemis mutés 2 % → 3 %',
          zh='{@MUTATION_CONSUMABLE_FRUIT}：异变敌人的基础掉落几率 2% → 3%',
          ja='{@MUTATION_CONSUMABLE_FRUIT}：変異した敵の基本ドロップ率 2% → 3%',
          ko='{@MUTATION_CONSUMABLE_FRUIT}: 돌연변이 적의 기본 드롭 확률 2% → 3%',
          zh_TW='{@MUTATION_CONSUMABLE_FRUIT}：異變敵人的基礎掉落機率 2% → 3%',
          ru='{@MUTATION_CONSUMABLE_FRUIT}: базовый шанс выпадения с мутировавших врагов 2% → 3%',
          pl='{@MUTATION_CONSUMABLE_FRUIT}: bazowa szansa na upuszczenie przez zmutowanych wrogów 2% → 3%',
          es='{@MUTATION_CONSUMABLE_FRUIT}: probabilidad base de soltarse de enemigos mutados 2% → 3%',
          pt='{@MUTATION_CONSUMABLE_FRUIT}: chance base de queda de inimigos mutados 2% → 3%',
          de='{@MUTATION_CONSUMABLE_FRUIT}: Basis-Dropchance mutierter Gegner 2% → 3%',
          tr='{@MUTATION_CONSUMABLE_FRUIT}: mutasyonlu düşmanlardan temel düşme şansı %2 → %3',
          it='{@MUTATION_CONSUMABLE_FRUIT}: probabilità base di rilascio dai nemici mutati 2% → 3%'),
    ]),
    ('1.2.0.0', [
        N(en='Initial mechanization: +5% damage per mecha power; every 4 mecha power also gives +1 piercing (all ranged weapons) and +1 bounce (ranged weapons that bounce). {@MECA_PARTS_CONSUMABLE}: 2% drop chance from mechanized enemies',
          fr='Mécanisation initiale : +5 % de dégâts par puissance méca ; toutes les 4 puissances méca, +1 perforation (toutes les armes à distance) et +1 rebond (armes à distance qui rebondissent). {@MECA_PARTS_CONSUMABLE} : 2 % de chance de butin sur les ennemis mécanisés',
          zh='机械初期性能：每点机械强度的伤害加成 5%，每 4 点机械强度额外提供 1 次穿透（所有远程武器）和弹射（有弹射的远程武器）。{@MECA_PARTS_CONSUMABLE}：机械敌人掉落几率 2%',
          ja='メカ化の初期性能：メカ強度1あたりダメージ+5%、メカ強度4ごとに貫通+1（すべての遠距離武器）と跳弾+1（跳弾のある遠距離武器）。{@MECA_PARTS_CONSUMABLE}：メカ化した敵のドロップ率 2%',
          ko='기계화 초기 성능: 기계 강도당 대미지 +5%, 기계 강도 4마다 관통 +1(모든 원거리 무기)과 튕김 +1(튕기는 원거리 무기). {@MECA_PARTS_CONSUMABLE}: 기계화 적 드롭 확률 2%',
          zh_TW='機械初期性能：每點機械強度的傷害加成 5%，每 4 點機械強度額外提供 1 次穿透（所有遠程武器）和彈射（有彈射的遠程武器）。{@MECA_PARTS_CONSUMABLE}：機械敵人掉落機率 2%',
          ru='Исходная механизация: +5% урона за единицу мехасилы; каждые 4 мехасилы дают +1 пробивание (всё оружие дальнего боя) и +1 рикошет (оружие дальнего боя с рикошетом). {@MECA_PARTS_CONSUMABLE}: шанс выпадения с механизированных врагов 2%',
          pl='Początkowa mechanizacja: +5% obrażeń za punkt mocy mecha; co 4 punkty +1 przebicie (wszystkie bronie dystansowe) i +1 odbicie (bronie dystansowe z odbiciami). {@MECA_PARTS_CONSUMABLE}: 2% szansy na upuszczenie przez zmechanizowanych wrogów',
          es='Mecanización inicial: +5% de daño por poder meca; cada 4 de poder meca, +1 perforación (todas las armas a distancia) y +1 rebote (armas a distancia que rebotan). {@MECA_PARTS_CONSUMABLE}: 2% de probabilidad de soltarse de enemigos mecanizados',
          pt='Mecanização inicial: +5% de dano por poder meca; a cada 4 de poder meca, +1 perfuração (todas as armas à distância) e +1 ricochete (armas à distância que ricocheteiam). {@MECA_PARTS_CONSUMABLE}: 2% de chance de queda de inimigos mecanizados',
          de='Ursprüngliche Mechanisierung: +5% Schaden pro Mecha-Stärke; alle 4 Mecha-Stärke +1 Durchdringen (alle Fernkampfwaffen) und +1 Abprallen (Fernkampfwaffen mit Abprallen). {@MECA_PARTS_CONSUMABLE}: 2% Dropchance bei mechanisierten Gegnern',
          tr='İlk mekanizasyon: mekanik güç başına +%5 hasar; her 4 mekanik güçte +1 delme (tüm menzilli silahlar) ve +1 sekme (seken menzilli silahlar). {@MECA_PARTS_CONSUMABLE}: mekanize düşmanlardan %2 düşme şansı',
          it='Meccanizzazione iniziale: +5% di danni per potenza meca; ogni 4 di potenza meca +1 perforazione (tutte le armi a distanza) e +1 rimbalzo (armi a distanza che rimbalzano). {@MECA_PARTS_CONSUMABLE}: 2% di probabilità di rilascio dai nemici meccanizzati'),
        N(en='Initial mutation: {@STAT_EVOLUTION} needed for 100% copy strength 150; for 70% strength and for copying pets, structures and other special effects 67. {@MUTATION_CONSUMABLE_FRUIT}: 2% drop chance from mutated enemies',
          fr='Mutation initiale : {@STAT_EVOLUTION} requise pour 100 % de puissance de copie 150 ; pour 70 % et la copie des familiers, structures et autres effets spéciaux 67. {@MUTATION_CONSUMABLE_FRUIT} : 2 % de chance de butin sur les ennemis mutés',
          zh='异变初期性能：复制效果 100% 强度阈值 150，70% 强度和复制宠物、构筑物等特殊效果阈值 67。{@MUTATION_CONSUMABLE_FRUIT}：异变敌人的掉落几率 2%',
          ja='変異の初期性能：コピー強度100%に必要な{@STAT_EVOLUTION} 150、強度70%とペット・建造物などの特殊効果のコピーに必要な値 67。{@MUTATION_CONSUMABLE_FRUIT}：変異した敵のドロップ率 2%',
          ko='돌연변이 초기 성능: 복제 강도 100%에 필요한 {@STAT_EVOLUTION} 150, 강도 70% 및 펫·구조물 등 특수 효과 복제에 필요한 값 67. {@MUTATION_CONSUMABLE_FRUIT}: 돌연변이 적 드롭 확률 2%',
          zh_TW='異變初期性能：複製效果 100% 強度閾值 150，70% 強度和複製寵物、構築物等特殊效果閾值 67。{@MUTATION_CONSUMABLE_FRUIT}：異變敵人的掉落機率 2%',
          ru='Исходная мутация: {@STAT_EVOLUTION} для 100% силы копии 150; для 70% силы и копирования питомцев, построек и других особых эффектов 67. {@MUTATION_CONSUMABLE_FRUIT}: шанс выпадения с мутировавших врагов 2%',
          pl='Początkowa mutacja: {@STAT_EVOLUTION} potrzebna do 100% siły kopii 150; do 70% siły i kopiowania zwierzaków, konstrukcji i innych efektów specjalnych 67. {@MUTATION_CONSUMABLE_FRUIT}: 2% szansy na upuszczenie przez zmutowanych wrogów',
          es='Mutación inicial: {@STAT_EVOLUTION} necesaria para el 100% de potencia de copia 150; para el 70% y para copiar mascotas, estructuras y otros efectos especiales 67. {@MUTATION_CONSUMABLE_FRUIT}: 2% de probabilidad de soltarse de enemigos mutados',
          pt='Mutação inicial: {@STAT_EVOLUTION} necessária para 100% de força da cópia 150; para 70% e para copiar mascotes, estruturas e outros efeitos especiais 67. {@MUTATION_CONSUMABLE_FRUIT}: 2% de chance de queda de inimigos mutados',
          de='Ursprüngliche Mutation: {@STAT_EVOLUTION} für 100% Kopierstärke 150; für 70% Stärke und das Kopieren von Haustieren, Bauwerken und anderen Spezialeffekten 67. {@MUTATION_CONSUMABLE_FRUIT}: 2% Dropchance bei mutierten Gegnern',
          tr='İlk mutasyon: %100 kopya gücü için gereken {@STAT_EVOLUTION} 150; %70 güç ve evcil hayvan, yapı gibi özel efektleri kopyalamak için 67. {@MUTATION_CONSUMABLE_FRUIT}: mutasyonlu düşmanlardan %2 düşme şansı',
          it='Mutazione iniziale: {@STAT_EVOLUTION} necessaria per il 100% di potenza della copia 150; per il 70% e per copiare animali, strutture e altri effetti speciali 67. {@MUTATION_CONSUMABLE_FRUIT}: 2% di probabilità di rilascio dai nemici mutati'),
        N(nat='rework', en='Shop: weapons you own appear more often: 20% → 23%, bonus during the first 5 waves (shrinking each wave) +5% → +7%, plus 2% per different weapon owned (up to 6)',
          fr='Boutique : les armes possédées apparaissent plus souvent : 20 % → 23 %, bonus des 5 premières vagues (décroissant à chaque vague) +5 % → +7 %, +2 % par arme différente possédée (jusqu\'à 6)',
          zh='商店：已持有武器的出现几率 20% → 23%，前 5 波额外加成（逐波递减）+5% → +7%；每持有一种不同武器再 +2%（最多计 6 种）',
          ja='ショップ：所持武器の出現率 20% → 23%、最初の5ウェーブのボーナス（ウェーブごとに減少）+5% → +7%。さらに異なる武器1種につき +2%（最大6種）',
          ko='상점: 보유한 무기 등장 확률 20% → 23%, 첫 5웨이브 보너스(웨이브마다 감소) +5% → +7%, 서로 다른 무기 1종당 +2% (최대 6종)',
          zh_TW='商店：已持有武器的出現機率 20% → 23%，前 5 波額外加成（逐波遞減）+5% → +7%；每持有一種不同武器再 +2%（最多計 6 種）',
          ru='Магазин: имеющееся оружие появляется чаще: 20% → 23%, бонус первых 5 волн (уменьшается с каждой волной) +5% → +7%, плюс 2% за каждое разное оружие (до 6)',
          pl='Sklep: posiadane bronie pojawiają się częściej: 20% → 23%, premia przez pierwsze 5 fal (malejąca z każdą falą) +5% → +7%, plus 2% za każdą inną posiadaną broń (do 6)',
          es='Tienda: las armas que tienes aparecen más: 20% → 23%, bonificación de las 5 primeras oleadas (decreciente cada oleada) +5% → +7%, más 2% por cada arma distinta (hasta 6)',
          pt='Loja: armas que você tem aparecem mais: 20% → 23%, bônus das 5 primeiras ondas (diminui a cada onda) +5% → +7%, mais 2% por arma diferente (até 6)',
          de='Shop: eigene Waffen erscheinen häufiger: 20% → 23%, Bonus in den ersten 5 Wellen (sinkt jede Welle) +5% → +7%, plus 2% pro unterschiedlicher Waffe (bis 6)',
          tr='Mağaza: sahip olunan silahlar daha sık çıkar: %20 → %23, ilk 5 dalga bonusu (her dalga azalır) +%5 → +%7, ayrıca her farklı silah için +%2 (en fazla 6)',
          it='Negozio: le armi possedute compaiono più spesso: 20% → 23%, bonus nelle prime 5 ondate (cala a ogni ondata) +5% → +7%, più 2% per ogni arma diversa (fino a 6)'),
        N(nat='rework', en='Shop: weapons of the same class as yours appear 1% more often per different weapon owned (up to 6)',
          fr='Boutique : les armes de la même classe que les vôtres apparaissent 1 % plus souvent par arme différente possédée (jusqu\'à 6)',
          zh='商店：每持有一种不同武器，其所属类别武器的出现几率 +1%（最多计 6 种）',
          ja='ショップ：異なる武器1種につき、同じクラスの武器の出現率 +1%（最大6種）',
          ko='상점: 서로 다른 무기 1종당 같은 계열 무기 등장 확률 +1% (최대 6종)',
          zh_TW='商店：每持有一種不同武器，其所屬類別武器的出現機率 +1%（最多計 6 種）',
          ru='Магазин: оружие того же класса появляется на 1% чаще за каждое разное оружие (до 6)',
          pl='Sklep: bronie tej samej klasy pojawiają się o 1% częściej za każdą inną posiadaną broń (do 6)',
          es='Tienda: las armas de la misma clase aparecen un 1% más por cada arma distinta (hasta 6)',
          pt='Loja: armas da mesma classe aparecem 1% mais por arma diferente (até 6)',
          de='Shop: Waffen derselben Klasse erscheinen pro unterschiedlicher Waffe 1% häufiger (bis 6)',
          tr='Mağaza: her farklı silah için aynı sınıftaki silahlar %1 daha sık çıkar (en fazla 6)',
          it='Negozio: le armi della stessa classe compaiono l\'1% più spesso per ogni arma diversa (fino a 6)'),
    ]),
]


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------
_snap_cache = {}


def _load_snap(ref, lang):
    k = (ref, lang)
    if k not in _snap_cache:
        raw = subprocess.check_output(['git', 'show', f'{ref}:public/data/brotato_data.{lang}.json'], cwd=CODEX_DIR)
        d = json.loads(raw.decode('utf-8'))
        _snap_cache[k] = {cat: {e['id']: e for e in d[cat]} for cat in ('weapons', 'items', 'characters')}
    return _snap_cache[k]


def _fmt(v, dp=None):
    if dp is not None:
        return ('%.*f' % (dp, float(v))).rstrip('0').rstrip('.')
    f = float(v)
    return str(int(f + 0.5) if f >= 0 else -int(-f + 0.5))   # JS Math.round


def _fill(tmpl, args):
    args = args or []

    def rep(m):
        i = int(m.group(1))
        a = args[i] if i < len(args) else None
        if not a:
            return m.group(0)
        if a.get('type') == 'linked':
            base = args[0]['value'] if args and args[0] else 0
            return _fmt(round(base) * a.get('linked_mult', 1), a.get('decimalPlaces'))
        if a.get('type') == 'random' and a.get('curse_min') is None:
            pass
        return _fmt(a['value'], a.get('decimalPlaces'))
    return re.sub(r'\{(\d+)\}', rep, tmpl or '')


def _plain(html):
    return re.sub(r'<[^>]+>', '', html or '')


class _Ctx:
    def __init__(self, data, tr, render):
        self.tr, self.render = tr, render
        self.cur = {cat: {e['id']: e for e in data[cat]} for cat in ('weapons', 'items', 'characters')}

    # {lang: filled text} for an effect of the data being built (text dict has all langs)
    def cur_eff(self, eff):
        t = eff.get('text') or {}
        return {L: _fill(t.get(L) or t.get('en', ''), t.get('args')) for L in LANGS}

    def render_eff(self, eff, parent_id, is_weapon):
        out = {}
        for L in LANGS:
            t, a = self.render(copy.deepcopy(eff), L, parent_id, is_weapon)
            out[L] = _fill(t, a)
        return out

    def snap_effs(self, ref, cat, eid):
        """[{lang: text}] for the effects of an entry in snapshot `ref` (or 'cur')."""
        if ref == 'cur':
            e = self.cur[cat].get(eid)
            return None if e is None else [self.cur_eff(x) for x in e.get('effects', [])]
        per_lang = {L: _load_snap(ref, L)[cat].get(eid) for L in LANGS}
        if per_lang['en'] is None:
            return None
        n = len(per_lang['en'].get('effects', []))
        out = []
        for i in range(n):
            d = {}
            for L in LANGS:
                x = per_lang[L]['effects'][i]
                t = x.get('text') or {}
                d[L] = _fill(t.get(L, ''), t.get('args'))
            out.append(d)
        return out

    def snap_entry(self, ref, cat, eid):
        if ref == 'cur':
            return self.cur[cat].get(eid)
        return _load_snap(ref, 'en')[cat].get(eid)

    def name(self, eid):
        for cat in ('weapons', 'items', 'characters'):
            e = self.cur[cat].get(eid)
            if e:
                return {L: e.get(f'name_{L}') or e.get('name_en') or eid for L in LANGS}
        return {L: eid for L in LANGS}

    def subst(self, text, L):
        return re.sub(r'\{@([A-Z0-9_]+)\}', lambda m: self.tr(m.group(1), L).strip(), text)   # some names end with a space (1.2.0.8 MUTATION_CONSUMABLE_FRUIT)


def _nums(html):
    return re.findall(r'\d+(?:\.\d+)?', _cmp_text(html))


def _cmp_text(html):
    """Text for comparison: markup removed except scaling tags, without their curse-only fixed="1"."""
    return re.sub(r'<(?!scaling)[^>]+>', '', html or '').replace(' fixed="1"', '')


def _join(vals):
    """Per-tier values; one value when every tier is the same."""
    return vals[0] if len(set(vals)) == 1 else ' / '.join(vals)


# ---------------------------------------------------------------------------
# Nature of a change (line['nat']): buff / nerf / rework / fix. Derived from the numbers where possible;
# ops can override with a trailing {'nat': ...} (all lines of the op) or {'nats': [...]} (per line).
# ---------------------------------------------------------------------------
NATS = ('buff', 'nerf', 'rework', 'fix')
_COLOR_NUM = re.compile(r'<span class="(zv[gr])">([^<]*)</span>')


_SCALING = re.compile(r'<scaling (?:fixed="1" )?type="([^"]+)" value="([^"]+)"')


def _colored_nums(html):
    """[(good?, number)] for the numbers in green / red spans (game's positive / negative colors)."""
    out = []
    for cls, txt in _COLOR_NUM.findall(html or ''):
        for n in re.findall(r'\d+(?:\.\d+)?', txt):
            out.append((cls == 'zvg', float(n)))
    return out


def _dir(ups, downs):
    if ups and not downs:
        return 'buff'
    if downs and not ups:
        return 'nerf'
    return 'rework' if ups and downs else None


def _nat_values(old, new, higher_better=True):
    """Compare per-tier numbers: all better -> buff, all worse -> nerf, mixed -> rework."""
    ups = downs = 0
    for a, b in zip(old, new):
        if a is None or b is None or a == b:
            continue
        better = (b > a) == higher_better
        ups += better
        downs += not better
    return _dir(ups, downs)


def _nat_chg(a, b):
    ca, cb = _colored_nums(a), _colored_nums(b)
    if ca == cb:   # only the scaling coefficients changed
        sa, sb = _SCALING.findall(a), _SCALING.findall(b)
        if [t for t, _ in sa] != [t for t, _ in sb]:
            return 'rework' if sa and sb else None
        return _nat_values([float(v) for _, v in sa], [float(v) for _, v in sb])
    if not ca or len(ca) != len(cb):
        return None
    ups = downs = 0
    for (ga, va), (gb, vb) in zip(ca, cb):
        if ga != gb:
            return None
        if va == vb:
            continue
        better = (vb > va) == ga
        ups += better
        downs += not better
    return _dir(ups, downs)


def _nat_text(html, added):
    """Effect line added / removed: good effect added = buff, bad effect added = nerf."""
    g = 'class="zvg"' in (html or '')
    r = 'class="zvr"' in (html or '')
    if g == r:
        return None
    return 'buff' if g == added else 'nerf'


def _diff_effects(old, new):
    """Align two effect-text lists ([{lang: text}]) -> [line]."""
    key = lambda d: _cmp_text(d['en'])   # keeps scaling values
    sm = difflib.SequenceMatcher(a=[key(x) for x in old], b=[key(x) for x in new], autojunk=False)
    lines = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        a, b = old[i1:i2], new[j1:j2]
        for k in range(max(len(a), len(b))):
            if k < len(a) and k < len(b):
                if _nums(a[k]['en']) != _nums(b[k]['en']):   # same numbers = rewording only
                    lines.append({'k': 'chg', 'from': a[k], 'to': b[k], 'nat': _nat_chg(a[k]['en'], b[k]['en'])})
            elif k < len(a):
                lines.append({'k': 'del', 'text': a[k], 'nat': _nat_text(a[k]['en'], False)})
            else:
                lines.append({'k': 'add', 'text': b[k], 'nat': _nat_text(b[k]['en'], True)})
    return lines


# weapon stat fields: (stats key, ui label key, formatter)
_PCT = lambda v: _fmt(v * 100) + '%'
_WEAPON_STATS = [
    ('damage', 'damage', _fmt),
    ('crit_chance', 'crit', _PCT),
    ('crit_damage', 'crit', lambda v: '×' + _fmt(v, 2)),
    ('cooldown', 'cooldown', lambda v: _fmt(v / 60, 2) + 's'),
    ('knockback', 'knockback', _fmt),
    ('max_range', 'range', _fmt),
    ('accuracy', 'accuracy', _PCT),
    ('lifesteal', 'lifesteal', _PCT),
    ('piercing', 'piercing', _fmt),
    ('bounce', 'bounce', _fmt),
    ('nb_projectiles', 'projectiles', _fmt),
]


def _tiers_label(tiers, all_tiers):
    if len(all_tiers) <= 1 or tiers == all_tiers:
        return ''
    return ' / '.join(ROMAN[t] for t in tiers)


def _weapon_family(ctx, ref, fam):
    src = ctx.cur['weapons'] if ref == 'cur' else _load_snap(ref, 'en')['weapons']
    return {e['tier']: e for e in src.values() if e.get('weapon_id') == fam}


def _snap_weapon(ctx, old_ref, new_ref, fam):
    old_t, new_t = _weapon_family(ctx, old_ref, fam), _weapon_family(ctx, new_ref, fam)
    lines = []
    removed = sorted(set(old_t) - set(new_t))
    if removed:
        lines.append({'k': 'tier_del', 'list': ' / '.join(ROMAN[t] for t in removed)})
    common = sorted(set(old_t) & set(new_t))
    if common:   # weapon classes (all tiers share them)
        sa, sb = old_t[common[0]].get('sets') or [], new_t[common[0]].get('sets') or []
        if sa != sb:
            cls = lambda ks: {L: ', '.join(ctx.tr(k, L) for k in ks) for L in LANGS}
            nat = 'buff' if set(sb) > set(sa) else ('nerf' if set(sb) < set(sa) else 'rework')
            lines.append({'k': 'stat', 'label': 'set', 'from': cls(sa), 'to': cls(sb), 'nat': nat})
    ov, nv = [old_t[t].get('value') for t in common], [new_t[t].get('value') for t in common]
    if ov != nv and None not in ov + nv:
        lines.append({'k': 'stat', 'label': 'price', 'from': _join([_fmt(v) for v in ov]),
                      'to': _join([_fmt(v) for v in nv]), 'nat': _nat_values(ov, nv, False)})
    for key, label, f in _WEAPON_STATS:
        ov = [old_t[t]['stats'].get(key) for t in common]
        nv = [new_t[t]['stats'].get(key) for t in common]
        if ov != nv and None not in ov + nv:
            lines.append({'k': 'stat', 'label': label, 'from': _join([f(v) for v in ov]),
                          'to': _join([f(v) for v in nv]), 'nat': _nat_values(ov, nv, key != 'cooldown')})
    # scaling stats: one line, all stats of a tier together
    tags = lambda e: ''.join(f'<scaling type="{k[5:]}" value="{v}" />' for k, v in e['stats'].get('scaling_stats', []))
    ov, nv = [tags(old_t[t]) for t in common], [tags(new_t[t]) for t in common]
    if ov != nv:
        nat = 'rework'   # same scaling stats in every tier: compare the coefficients
        so = [dict(old_t[t]['stats'].get('scaling_stats', [])) for t in common]
        sn = [dict(new_t[t]['stats'].get('scaling_stats', [])) for t in common]
        if all(set(a) == set(b) for a, b in zip(so, sn)):
            nat = _nat_values([v for d in so for _, v in sorted(d.items())], [v for d in sn for _, v in sorted(d.items())])
        lines.append({'k': 'stat', 'label': '', 'from': _join(ov), 'to': _join(nv), 'nat': nat})
    # effects, grouped by identical change across tiers
    groups = {}
    for t in common:
        o = ctx.snap_effs(old_ref, 'weapons', old_t[t]['id']) or []
        n = ctx.snap_effs(new_ref, 'weapons', new_t[t]['id']) or []
        for ln in _diff_effects(o, n):
            k = json.dumps(ln, ensure_ascii=False, sort_keys=True)
            groups.setdefault(k, (ln, []))[1].append(t)
    for ln, ts in groups.values():
        lab = _tiers_label(ts, common)
        if lab:
            ln['tiers'] = lab
        lines.append(ln)
    return lines


def _set_dotted(d, path, v):
    ks = path.split('.')
    for k in ks[:-1]:
        d = d.setdefault(k, {})
    d[ks[-1]] = v


def _get_dotted(d, path):
    for k in path.split('.'):
        d = (d or {}).get(k)
    return d


def _find_eff(entry, match):
    for e in entry.get('effects', []):
        if match in (e.get('key'), e.get('text_key')):
            return e
    raise KeyError(f"{entry['id']}: no effect {match}")


def _entry_lines(ctx, eid, ops):
    is_weapon = eid.startswith('weapon_') and eid not in ctx.cur['weapons']
    cat = 'weapons' if is_weapon else ('characters' if eid.startswith('character_') else 'items')
    entry = None if is_weapon else ctx.cur[cat].get(eid)
    if not is_weapon and entry is None:
        raise KeyError(f'history: unknown entry {eid}')
    lines = []
    for op in ops:
        ov = op[-1] if isinstance(op[-1], dict) and ({'nat', 'nats'} & set(op[-1])) else None
        if ov:
            op = op[:-1]
        n0 = len(lines)
        _op_lines(ctx, eid, op, lines, entry, cat, is_weapon)
        new = lines[n0:]
        if ov and 'nat' in ov:
            for ln in new:
                ln['nat'] = ov['nat']
        elif ov:
            assert len(ov['nats']) == len(new), (eid, op, len(new))
            for ln, n in zip(new, ov['nats']):
                if n:
                    ln['nat'] = n
        for ln in new:
            assert ln.get('nat') in NATS + (None,), (eid, ln.get('nat'))
            if ln.get('nat') is None:
                ln.pop('nat', None)
                if ln['k'] != 'new':
                    UNTAGGED.append((eid, ln))
    if not lines:
        raise ValueError(f'history: {eid} {ops} produced no lines')
    return lines


UNTAGGED = []   # lines without a nature, reported by build_history


def _op_lines(ctx, eid, op, lines, entry, cat, is_weapon):
    if True:
        kind = op[0]
        if kind == 'snap':
            _, a, b = op
            if is_weapon:
                lines += _snap_weapon(ctx, a, b, eid)
                return
            lines += _diff_effects(ctx.snap_effs(a, cat, eid) or [], ctx.snap_effs(b, cat, eid) or [])
            ea, eb = ctx.snap_entry(a, cat, eid), ctx.snap_entry(b, cat, eid)
            if ea and eb and ea.get('value') != eb.get('value'):
                lines.append({'k': 'stat', 'label': 'price', 'from': _fmt(ea.get('value')),
                              'to': _fmt(eb.get('value')), 'nat': _nat_values([ea.get('value')], [eb.get('value')], False)})
            if ea and eb and ea.get('max_nb') != eb.get('max_nb'):
                lines.append({'k': 'stat', 'label': 'histMaxNb', 'from': _fmt(ea.get('max_nb')),
                              'to': _fmt(eb.get('max_nb')), 'nat': _nat_values([ea.get('max_nb')], [eb.get('max_nb')])})
        elif kind == 'eff':
            _, match, old = op
            cur = _find_eff(entry, match)
            pid, isw = cur.get('_parent_id', eid), cur.get('_is_weapon', False)
            base = {k: v for k, v in cur.items() if k not in ('text', 'mut_args', 'icon')}
            olde = copy.deepcopy(base)
            for k, v in old.items():
                _set_dotted(olde, k, v)
            t_old, t_new = ctx.render_eff(olde, pid, isw), ctx.cur_eff(cur)
            if _plain(t_old['en']) != _plain(t_new['en']):
                lines.append({'k': 'chg', 'from': t_old, 'to': t_new, 'nat': _nat_chg(t_old['en'], t_new['en'])})
            else:   # value not shown in the text
                k0 = next(iter(old))
                lines.append({'k': 'stat', 'label_text': t_new, 'from': _fmt(old[k0]),
                              'to': _fmt(_get_dotted(base, k0))})
        elif kind == 'add_eff':
            t = ctx.cur_eff(_find_eff(entry, op[1]))
            lines.append({'k': 'add', 'text': t, 'nat': _nat_text(t['en'], True)})
        elif kind == 'del_eff':
            t = ctx.render_eff(op[1], eid, False)
            lines.append({'k': 'del', 'text': t, 'nat': _nat_text(t['en'], False)})
        elif kind == 'start':
            _, add, rem = op
            # removing a starting weapon: usually one that didn't suit the character
            lines.append({'k': 'start', 'add': [ctx.name(x) for x in add], 'del': [ctx.name(x) for x in rem],
                          'nat': 'buff' if add and not rem else ('fix' if rem and not add else 'rework')})
        elif kind == 'ban':   # items a character can't use (or that misbehave for it)
            lines.append({'k': 'ban', 'add': [ctx.name(x) for x in op[1]], 'nat': 'fix'})
        elif kind == 'no_upgrade':
            lines.append({'k': 'no_upgrade', 'stat': {L: ctx.tr(op[1].upper(), L) for L in LANGS}, 'nat': 'fix'})
        elif kind == 'start_for':
            lines.append({'k': 'start_for', 'names': [ctx.name(x) for x in op[1]], 'nat': 'buff'})
        elif kind == 'new':
            lines.append({'k': 'new'})
        elif kind == 'note':
            lines.append({'k': 'note', 'text': {L: ctx.subst(op[1][L], L) for L in LANGS}, 'nat': op[1].get('_nat')})
        else:
            raise ValueError(kind)


def _vkey(v):
    return [int(x) for x in re.findall(r'\d+', v)]


FROZEN_PATH = CODEX_DIR / 'history_frozen.json'


def build_history(data, tr, render, freeze=False):
    """-> (entry_history {id: [{v, lines}]}, mech_history [{v, lines}]); texts are {lang: str}.

    Versions listed in history_frozen.json are taken from it as they are and their definitions
    here are skipped, so only newer versions are diffed (against 'cur'). freeze=True recomputes
    every defined version and rewrites the file: run it before switching to a new game version.
    """
    frozen = {'versions': [], 'entries': {}, 'mech': []}
    if not freeze and FROZEN_PATH.exists():
        frozen = json.loads(FROZEN_PATH.read_text(encoding='utf-8'))
    done = set(frozen['versions'])
    ctx = _Ctx(data, tr, render)
    hist = copy.deepcopy(frozen['entries'])
    stale = []
    for v, eid, ops in ENTRY_HISTORY:
        if v in done:
            if not any(x['v'] == v for x in hist.get(eid, [])):
                stale.append((v, eid))
            continue
        lst = hist.setdefault(eid, [])
        same = next((x for x in lst if x['v'] == v), None)
        if same:
            same['lines'] += _entry_lines(ctx, eid, ops)
        else:
            lst.append({'v': v, 'lines': _entry_lines(ctx, eid, ops)})
    for lst in hist.values():
        lst.sort(key=lambda x: _vkey(x['v']), reverse=True)
    def mech_line(n):
        nat = n.get('_nat')
        ln = {'k': 'note', 'text': {L: ctx.subst(n[L], L) for L in LANGS}}
        if nat:
            assert nat in NATS, nat
            ln['nat'] = nat
        return ln
    mech = copy.deepcopy(frozen['mech'])
    mech += [{'v': v, 'lines': [mech_line(n) for n in notes]} for v, notes in MECH_HISTORY if v not in done]
    mech.sort(key=lambda x: _vkey(x['v']), reverse=True)
    for eid, ln in UNTAGGED:
        print(f"  history: no nature for {eid} {ln['k']}: {str(ln.get('to') or ln.get('text') or ln)[:80]}")
    for v, eid in stale:
        print(f"  history: {v} is frozen, new entry {eid} ignored (rerun with --freeze-history)")
    if freeze:
        versions = sorted({v for v, _, _ in ENTRY_HISTORY} | {v for v, _ in MECH_HISTORY}, key=_vkey)
        FROZEN_PATH.write_text(json.dumps({'versions': versions, 'entries': hist, 'mech': mech},
                                          ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f"  history: froze {', '.join(versions)} -> {FROZEN_PATH.name}")
    return hist, mech


def prune_lang(obj, L):
    """Replace every {lang: text} dict with its text for L."""
    if isinstance(obj, dict):
        if 'en' in obj and set(obj) <= set(LANGS):
            return obj.get(L) or obj['en']
        return {k: prune_lang(v, L) for k, v in obj.items()}
    if isinstance(obj, list):
        return [prune_lang(x, L) for x in obj]
    return obj
