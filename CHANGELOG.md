# Changelog

## 0.47.2 — Home Assistant 2026.12.3, le serveur Matter 1.6.2 (2026-12-20)

**Une montée de version de sécurité.** Home Assistant 2026.8.3 tombe sous
l'avis orjson (critique, corrigé en 2026.12.2) : le docteur de la maison le
lisait en rouge (`repairs: 1 open`), et la flotte stricte arrêtait chaque
converge du cerveau après l'`apply`. Le profil `ct` passe à **2026.12.3**.

**Le serveur Matter suit le client que Home Assistant épingle** (la règle du
profil) : 2026.12 porte `matter-python-client` 1.6.1, donc la ligne 1.6 et
son dernier correctif, **matterjs-server 1.6.2** (depuis 1.3.3). Une maison ne
peut pas surcharger `matter_server` seule (le schéma ne l'ouvre pas), d'où
cette version plutôt qu'un `pins:` de maison.

**Lu à la source avant de couper :** les membres de `default_config` sont les
mêmes vingt et un en 2026.8.3 et 2026.12.3 (la liste écrite de `base.yml`
tient) ; l'API dont l'oreille a besoin (`subscribe_events`,
`EventType.NODE_EVENT`, `adapter.matter_client`) est inchangée ; le plafond de
huit pressions de `components/matter/event.py` est toujours là, l'oreille
garde sa raison d'être.

## 0.47.1 — le docteur lit le chemin du déclencheur (2026-09-28)

**Le premier converge de 0.47 : la maison posée, le docteur rouge.** Sa
recherche des références (`doctor.py`, `REF_RE`) prenait tout `domaine.objet`
d'un paquet pour une entité, et `event` est un domaine : le nouveau
`trigger.event.data.notches` d'un tour de molette se lisait `event.data`,
« une entité que les fichiers nomment et que le cerveau n'a pas » — rouge, et
la flotte stricte arrêtait la pièce après l'`apply` (lu en direct, 22:03).
Ce qui suit `trigger.` est le chemin du déclencheur lui-même, jamais une
entité : un regard en arrière de plus dans le motif.

**LA PREUVE :** un test (`test_a_triggers_own_path_is_no_reference`) ; le
docteur corrigé lancé sur le cerveau, en lecture seule, depuis les sources :
« 239 entities the files name, all in the brain », 11 verts, 0 rouge — le
même cerveau que le docteur de 0.47.0 disait rouge une minute avant.

## 0.47.0 — la molette qui tourne (2026-09-28)

**La vraie raison des molettes muettes, lue à la source.** Tom a essayé la
molette du lit de 0.46 et l'a tournée comme on tourne une molette : 17, 18
crans d'un coup. Rien. Un cran : oui. Home Assistant 2026.8.3 plafonne la
liste des pressions multiples d'un bouton Matter à huit
(`components/matter/event.py` : `min(MultiPressMax, 8)`) et **rend en silence
un total au-dessus** (`if event_type not in self.event_types: return`, aucune
ligne de journal) — un vrai tour de BILRESA fait 10 à 18 crans : les deux
molettes de la maison avaient perdu chaque vrai tour depuis leur appairage.

**L'oreille, quatrième locataire du composant** (`ear.py`, son arithmétique
dans `turns.py`, que la suite lit telle quelle — `tests/test_ear.py`). Elle
écoute le serveur Matter lui-même par le client Matter de Home Assistant
(celui de ses entités `event`), cran par cran : le premier cran à l'instant,
puis ce qui s'est amassé au plus toutes les `THROTTLE` secondes (0,3 : une
lumière Matter met 0,1 à 0,5 s à dire oui), et le reste quand le tour
s'achève — un tour de 18 fait 18 crans, dits en une poignée de pas. Elle tire
`regie_turn {entity_id, notches}`, le point nommé par sa propre entité
`event`. Trouvé par le test avant la maison : un minuteur posé à `last +
THROTTLE` se lit un cheveu sous `THROTTLE` en virgule flottante et redemande
1e-17 s plus tard pour toujours — à une milliseconde près, c'est l'heure
(`EARLY`).

**Une molette, deux automations.** Les gestes du bouton restent sur
l'entité `event` (mode restart : le geste suivant finit un maintien) ; les
TOURS ont la leur, `regie_<pièce>_<molette>_turns`, sur `regie_turn`, en
file (`queued`) — un tour arrive en quelques pas par seconde, et un redémarrage
annule la commande d'une lumière en vol (`helpers/script.py` 2026.8.3 : une
exécution arrêtée annule son action longue).

**`level: step, lit: true`** — le niveau de ce qui est ALLUMÉ dans la pièce,
et de rien d'autre (le groupe de la pièce allumerait chacune de ses
lumières). Jusqu'au plancher, c'est l'extinction (Home Assistant éteint une
lumière qu'un pas mène à 0, lu à la source) ; depuis le noir, un tour vers le
haut allume le premier des `looks:` du canal. La molette du lit de Tom : son
canal 1 est la main sur la lumière, « me controlling the light up/down ».
`check` refuse `lit` ailleurs que sur un `level: step` de la pièce.

**LA PREUVE :** 492 → 499 tests ; l'oreille importée dans l'image épinglée de
Home Assistant et la signature de `subscribe_events` lue sur la bibliothèque
réelle ; le rendu de la vraie maison comparé au vivant : les deux molettes
passent leurs tours à `regie_turn`, les autres télécommandes ne changent que
d'une ligne de commentaire.

## 0.46.0 — la molette du lit (2026-09-28)

**« Les molettes muettes », lu sur la maison vivante.** La molette du lit
recevait les gestes de Tom et n'allumait rien : son canal 1 visait un rôle
que rien ne remplit, son canal 2 un projecteur débranché, et son canal 3
perdait chaque premier geste — le 18 à 04:26, deux clics dans le noir, tous
deux jetés. Tom, ensuite : « let's think about what I do when I'm on my bed
exactly : read, wakeup, sleep time ». Quatre choses, une par ce que la nuit
a montré.

**Le premier geste après un redémarrage compte.** Une entité `event.*` lit
`unknown` après chaque démarrage de Home Assistant, et la garde des remotes
Matter refusait toute nouvelle heure qui en sortait — le premier geste de
chaque bouton, jusqu'au redémarrage suivant. Ce que la garde craignait (un
nœud qui revient et rejoue) se lit `unavailable → unknown`, jamais une heure :
une heure sortie d'un `unknown` tenu plus d'une minute (`REPLAY_S`) est un
geste ; `unavailable` et le retour ne le sont toujours pas.

**Un canal de looks.** Un canal de molette peut nommer `looks:` au lieu d'un
rôle ou d'une chose : il parle pour la pièce de la molette. Le tour marche ces
looks un par tour, du plus sombre au plus clair (le mot neuf `look: step`) —
en haut il tient, sous le premier c'est l'extinction, un tour vers le bas
depuis une pièce éteinte ne fait rien, et une pièce dont les lumières sont
toutes éteintes est à `off` quoi que dise sa mémoire. Le clic est le look de
l'heure (le rayon `scenes` de `dimmer_wheel`) ; double, triple, maintien, la
pièce les dit. `check` refuse un canal qui nomme les deux, une liste vide, un
look que la pièce ne rend pas, et dit ce que le tour marche.

**L'extinction qui s'estompe.** `look: off` prend `fade:` (secondes, 0–600) :
les lumières allumées de la pièce descendent au plancher sur ce temps, PUIS
s'éteignent. Lu en direct le 28 : Home Assistant envoie à une lumière Matter
un `onOff.off` nu pour une extinction demandée sur 5 s — la transition est
perdue ; la rampe est donc celle du niveau, l'extinction la suit.

**Un look qui s'allume en fondu part du noir.** Un rôle dont le look écrit une
`transition` monte depuis le plancher (1 %, dans le blanc ou la couleur du
look, d'un coup) quand sa lumière est éteinte — lu le même soir : une applique
Govee à qui l'on demandait 80 % sur 20 s depuis l'extinction s'ouvrait au
quart, le niveau qu'elle avait tenu en dernier. Et le `fade` d'un appelant
remplace la transition écrite : un tour de molette pose le look tout de suite
(`STEP_FADE`, 0,4 s), un clic prend la minute.

**LA PREUVE :** 482 → 492 tests ; la garde, cas par cas sous jinja avec un
témoin (l'ancienne garde rendait `False` pour le seul cas qui change —
`unknown` tenu neuf heures —, la neuve `True`) ; le rendu de la vraie maison
(sur le cerveau, dans `/tmp`, secrets factices) comparé au rendu vivant :
seules changent la garde des deux remotes Matter et le bloc de fondu des six
scripts d'extinction, inerte tant qu'on ne demande rien.

## 0.45.2 — le bouton et la page se répondent (2026-09-08)

**V15, le dernier verdict de l'audit.** « Pas de page Réglages pour une
pièce sans rien à régler » — le bouton « Réglages » de `_room()` (`dash.py`)
était posé sans aucune condition, tandis que `build()` ne construisait la vue
`<pièce>-settings` que si une carte de pack ou `health_cards()` répondait
quelque chose. Une pièce sans aucune chose et sans aucune carte de pack
tombait entre les deux : un bouton qui menait à une page jamais construite.

**Le choix de Tom (pas une lecture qui tranche seule) : le bouton reste pour
toute pièce qui a QUELQUE CHOSE à montrer, pas seulement quelque chose à
régler.** Une pièce sans lumière mais avec un capteur (la Cuisine du témoin :
aucun rôle, aucune scène) garde sa page — ses cartes de santé (« Santé de la
pièce ») sont tout ce qu'elle a à dire, et rien d'autre ne les montre. Seule
une pièce **vraiment vide** (aucune chose, aucune carte de pack) perd le
bouton : `build()` calcule une fois `has_settings = bool(cards or
health_cards(house, area))` et la passe à `_room()`, qui pose le bouton sous
la même condition que `build()` pose la page — les deux lisent maintenant la
même phrase.

**LA PREUVE :** le rendu du témoin, byte pour byte identique — aucune pièce
du témoin ne touche ce chemin (chacune a au moins une chose) —, un test
neuf (`test_a_room_with_nothing_gets_no_reglages_page`) qui ajoute une pièce
vide et vérifie l'absence du bouton et de la page, pendant qu'une pièce à un
seul capteur (la Cuisine) garde les deux ; 482 tests verts.

L'audit des quinze verdicts est clos : V1–V15 tous atterris, H52 landing 1
posé, landings 2/3 en attente d'un ami nommé.

## 0.45.1 — le rendu retrouve le C qui dormait à côté (2026-09-08)

**V11, le rendu sous les trois secondes.** L'audit avait mesuré un rendu à
huit secondes — assis au milieu de chaque converge et de chaque passage de
suite, la taxe de tout atterrissage à venir. La lecture d'abord (`cProfile`,
puis un traçage site par site de chaque appel YAML sur un rendu du témoin) :
**les deux tiers du temps** vivaient dans `yaml.safe_load`/`safe_dump` — le
chargeur et l'écrivain **purs Python**, alors que le venv du produit
embarque déjà libyaml (`yaml.__with_libyaml__` vrai, dans le toolbox comme
sur ce portable) et que `yaml.safe_load`/`safe_dump` ne le savent jamais :
ils construisent un `SafeLoader`/`SafeDumper` pur Python à chaque appel,
huit fois plus lent que `CSafeLoader`/`CSafeDumper` sur les mêmes données
(656 ms → 78 ms pour lire les 21 paquets d'un rendu, mesuré à part).

**`yamlio.py`** : deux fonctions, `load`/`dump`, qui passent
`Loader=yaml.CSafeLoader` / `Dumper=yaml.CSafeDumper` — mêmes balises, mêmes
règles que `SafeLoader`/`SafeDumper`, seul le moteur dessous change — posées
sur chaque site du chemin `load_house`/`render` : `house.py`, `include.py`,
`theme.py`, `packs.py`, `labels.py`, `profiles.py`, `hands.py`,
`secrets.py`, `render.py`, et le `compiler.py` du pack fx lui-même (importé
par chemin, `from regie import yamlio` — comme `regie.errors`/`regie.house`
déjà).

**Deux relectures trouvées à côté, sur le précédent que fx pose déjà**
(`_library()` est `@cache` depuis 0.44, avec sa propre note : « relu à
chaque appel jusqu'à 0.44 — 200 ms la fois ») : `theme.library()` relisait
les six fichiers du thème **quatre fois par rendu** (`context()` appelle
`house.theme()` quatre fois — une fois nommée, trois fois dans des lambdas
qui en refont chacune le calcul) ; `render.base_plan()` /
`base_components()` / `base_default_config()` relisaient chacune
`base.yml` séparément. Un seul `@cache` par fichier statique du produit
suffit — rien de ce qu'il tient ne change sous un process.

**LA PREUVE, la méthode de V14 :** le rendu du témoin, **54 fichiers,
identiques octet pour octet** avant et après ; la sortie de `regie check`,
**identique ligne à ligne** ; 481 tests verts. Dans le conteneur
python:3.13-slim de la release : la suite **5 min 10** (contre environ
8 minutes avant, l'ordre de grandeur porté par V9 puis V12) ; un `regie
render` en processus frais — import, lecture, rendu, les trois étapes
mesurées à part — **≈1,4 à 2,0 s**, contre **≈3,1 à 3,5 s** avant.

**V15, lu et laissé ouvert.** « Pas de page Réglages pour une pièce sans
lumière » : la lecture trouve le bouton « Réglages » de `_room()` (dash.py)
posé sans aucune condition, et la vue elle-même construite dès que
`health_cards()` ou une carte de pack répond quelque chose — ce qui reste
vrai dès qu'une pièce porte NE SERAIT-CE QU'une chose, lumière ou non. Un
essai construit (une pièce « Cave », un seul capteur, aucune lumière)
montre la page entière, pas de lien mort — donc pas le bug qu'on pourrait
craindre, plutôt une page qui existe et ne règle rien. La lecture ne
tranche pas seule si « Réglages » doit se fermer aux pièces sans lumière
précisément, ou plus largement aux pièces sans rien à régler (les rôles
d'une pièce ne sont pas tous des lumières — écran, enceinte…) : une
décision de Tom, pas un fichier à changer à l'aveugle. Laissé pour une
prochaine session.

## 0.45.0 — une chose voyage seule (2026-09-08)

**H52, atterrissage 1 — et le cinquième crochet.** L'audit demandait si un
effet, un look ou le geste d'une télécommande pouvaient partir chez un ami qui
ne fait pas tourner La Régie. La lecture a répondu : un ami prend une chose par
**trois portes** — l'Import de l'application (un *blueprint*, depuis une URL :
aucun fichier ouvert, aucun assistant à créer, ré-importer = mettre à jour), le
dossier de configuration (un *package* : une main dans un fichier, aucun chemin
de mise à jour) et HACS (du **code**, rien d'autre) — et **seule la première
est ouverte à quelqu'un qui n'ouvre jamais un fichier**. Elle ne prend qu'un
blueprint, et un blueprint **ne sait pas fabriquer un helper**. Donc tout
contrat qui voyage doit n'en demander aucun.

**L'effet était déjà prêt.** Lu sur les paquets rendus du cerveau :
`script.fx_strike` nomme **quatre** choses hors de lui-même, et les quatre sont
des services de Home Assistant (`light.turn_on`, `scene.create`,
`scene.turn_on`, `scene.delete`). Zéro nom de la maison dans les 28 scripts
d'effets. Son contrat, ce sont ses deux champs — `target` et `restore` — remplis
à chaque appel : **le blueprint ne demande donc RIEN à l'import**. Le fichier
*est* le script que la maison exécute, avec six lignes au-dessus.

**Le cinquième crochet — `share(house, kind, id)`.** Le pack qui rend une chose
est celui qui sait la préparer pour le voyage (la règle de V14, reprise) : le
moteur garde le verbe et les refus, le pack garde le dépouillement. Le crochet
rend `{nom de fichier: texte}`, ou **`None` quand la sorte n'est pas la sienne**
— c'est ainsi que le moteur trouve le seul pack qui possède `fx` sans registre
que quelqu'un devrait tenir à jour. `id` absent veut dire *tout ce que cette
maison pourrait envoyer de cette sorte*. Une chose qui ne peut pas voyager lève
une `HouseError` **dans les mots du pack**, jamais un silence.

Et **fx en est le premier usager, dans la release qui l'ajoute** : un mécanisme
sans usager réel n'est pas prouvé (la règle de V9).

**Ce que le moteur refuse lui-même**, pour qu'aucun pack n'ait à le faire : une
sorte que personne ne partage (la phrase nomme les packs qui partagent quelque
chose), un crochet qui répond la mauvaise forme, un pack qui réclame une sorte
et ne donne aucun fichier, et **un nom de fichier qui sort du dossier** où on
l'écrit — un `..` est une erreur bien plus souvent qu'un plan.

**Ce que le pack fx décide, et qui n'appartient qu'à lui :**

* **sa bibliothèque, pas sa liste `enable:`** — ce qu'une maison *exécute* sur
  ses plafonds et ce qu'elle *accepte d'envoyer* sont deux questions ; une forme
  qu'elle n'active pas reste une forme qu'elle a écrite ;
* **toujours compilé pour `ha`**, quel que soit le backend de la maison : la
  boucle générique des services de lumière est exactement ce qu'un cerveau nu
  possède, et un fichier compilé pour une radio que son cerveau ne pilote pas
  serait une promesse, pas un cadeau ;
* **les mots blancs de la maison partent avec** : un `warm` réglé à 2400 K part
  à 2400 K, parce que c'est ce que la forme veut dire ici ;
* **la prose qu'un inconnu lit** — la description du blueprint dit la forme, ses
  champs, et **ce que l'enveloppe a étiré** : une forme qui demande des pas de
  40 ms reçoit le plancher de 50 ms de Home Assistant, et le dit là plutôt que
  de se faire sentir comme un effet qui traîne.

**Un fichier qui voyage ne nomme aucune maison.** Le même script rendu pour
celle-ci porte toujours son label : c'est **une seule fonction**, distinguée par
un argument (`house_label=None`). Rien d'autre n'a bougé entre les deux — le
test le vérifie clé par clé.

**`share.url:` dans `home.yml`** — la base à laquelle le nom d'un fichier est
ajouté pour faire l'URL qu'un ami colle dans son application. Une maison qui
n'en déclare aucune rend quand même ses fichiers, et s'entend dire qu'elle ne
partage pas encore.

**L'étagère du produit — [`blueprints/`](blueprints).** 33 formes, un fichier
chacune, sous `script/regie/`, plus un README qui est la porte d'entrée d'un
ami. **Ils sont rendus, jamais écrits à la main** : la CI les rend depuis la
maison-témoin à chaque poussée et à chaque tag, et refuse un arbre dont les
formes rendraient autre chose — la discipline des trois marques de version,
appliquée aux bagages, parce que ces fichiers *sont* les URL publiques.

**LA PREUVE, dans un conteneur Home Assistant 2026.8.3 jetable** (l'image du
cerveau, `--network none`, la configuration sous `/tmp`, retirée après ; le
cerveau n'a pas été touché) : les **33 blueprints** montés en 33 scripts par
`use_blueprint:` — `check_config` **Successful config**, sortie 0, aucune
erreur, et `fx_strike` **garde ses cinq champs avec leurs sélecteurs**
(`target` en `entity/light/multiple`, `colour` en texte, `intensity` et `back`
en nombres, `restore` en booléen) et sa séquence entière, du `scene.create` au
`scene.delete`.

**Trouvé à côté, et laissé tel quel** : le sélecteur de `intensity` va de 0 à
3600 (le `max` des champs numériques est 3600 sauf pour `level`), alors que
c'est un pourcentage. C'est ce que la maison rend déjà aujourd'hui ; le corriger
aurait changé les fichiers rendus du cerveau au milieu d'un atterrissage qui
promet `changed=0`.

## 0.44.0 — fx est le premier greffon (2026-09-08)

**V14 de l'audit, la dernière des trois.** V9 avait donné au dossier d'un pack
la forme d'un greffon — `hooks.py` à côté de `pack.yml`, appelé au `check`, au
`context` et à l'`apply` — et fx fut l'un des deux premiers cas d'usage sortis
du moteur. Mais son **compilateur de 446 lignes** et son fragment de schéma
vivaient encore dans l'arbre du moteur : le dossier `packs/fx/` portait les
briques et les enveloppes, et l'arithmétique qui transforme les unes par les
autres était ailleurs. Elle est rentrée. **Le moteur ne porte plus une seule
ligne de l'arithmétique d'une forme.**

**Ce qui a bougé — et rien d'autre :**

* `src/regie/fx.py` → **`src/regie/packs/fx/compiler.py`**, 446 lignes, mot pour
  mot ;
* les 137 lignes du bloc `fx:` de `home.schema.json` → **`packs/fx/schema.json`**,
  déclaré par `schema:` dans le `pack.yml`. Une maison qui ne porte pas le pack
  `fx` n'a plus de bloc `fx:` du tout — c'est ce que veut dire un fragment ;
* `palette.moves_colour` → le compilateur. **C'est ce que la lecture a trouvé, et
  que la feuille de route ne nommait pas** : le moteur marchait dans les `steps`
  d'une forme, ses briques `use:` et ses `$champs` pour décider si elle envoie
  une COULEUR (la palette le demande pour savoir sur quelle ampoule un signe de
  vie peut se poser — une forme de niveau se pose sur n'importe laquelle, une
  forme de couleur casse la rampe d'une dérive et ne se pose que sur une ampoule
  immobile). Laisser ça derrière aurait fait de V14 un demi-déménagement ;
* `KELVIN` (warm / neutral / cool = 2700 / 4000 / 5500) est monté dans
  `house.py`, en sens inverse : ce ne sont pas les mots des effets, ce sont **les
  mots blancs de la MAISON** — un look dit `ct: warm`, `regie look` relit une
  ampoule dans un de ces mots, la palette peint avec, et une maison les redéfinit
  par `fx.kelvin:`. Ils vivaient dans le compilateur parce que les effets en ont
  eu besoin les premiers ; le compilateur les lit maintenant chez le moteur.

**Un quatrième point d'appel : `vocabulary`.** Le moteur avait besoin de deux
choses de fx AVANT tout rendu — quelles formes existent, et lesquelles envoient
une couleur. Aucun des trois crochets ne pouvait répondre : `context` ne tourne
qu'au rendu. Alors `vocabulary(house)` rend **`(mots, lignes)`** — les mots que
ce pack ajoute à la maison, fusionnés à plat sous la règle du contexte (deux
packs qui réclament un même mot est une faute, jamais un écrasement silencieux),
et les lignes que `regie check` imprime sous le vocabulaire, dans les mots du
pack. **C'est ainsi qu'un pack lit le vocabulaire d'un autre sans l'importer :**
`house.shapes()` est désormais la réponse du pack fx — `{nom: {"moves_colour":
bool}}` — et la ligne `fx: backend ha (step 0.05 s) · 33 script(s): …` avec
chacun de ses étirements est écrite par le pack, plus par `cli.py`.

**Le module déclaré est le VISAGE du pack, pas la limite de son code.** Il est
chargé comme un paquet dont le chemin de recherche est le dossier du pack :
`hooks.py` dit `from .compiler import …` et le reste du pack vit à côté —
dedans, jamais dehors (`from ..ailleurs` ne s'importe pas, et le dit). C'est ce
qui a permis au compilateur de rentrer, et c'est ce qui permet à une maison
d'apporter ses propres formes, sa propre enveloppe et son propre compilateur :
un dossier, aux mêmes conditions exactement. Le pack fx est le cas travaillé —
`shapes/`, `backends/`, `hooks.py`, `compiler.py`, `schema.json`,
`templates/`, `tests/` : le cas d'usage entier dans un dossier.

**La bibliothèque est lue une fois par chargement.** `product_shapes()` relisait
trente-trois fichiers à chaque appel — 205 ms, trois ou quatre fois par maison
chargée — alors qu'ils ne peuvent pas changer sous un chargement. La table est
en cache et chaque appel en rend une copie fraîche, donc le quatrième crochet
ne coûte rien et la suite y gagne. **Et un pack ré-importé l'est ENTIER** : les
modules à côté du visage sont retirés de `sys.modules` avant l'exécution, sinon
une maison chargée deux fois de suite ferait tourner le code du chargement
précédent — ce qui est exactement ce qu'une suite fait, et ce qu'une maison
fait à chaque `regie` d'une paire de sessions.

**LA PREUVE — rien de ce qu'une maison lit n'a bougé :**

* le rendu de la maison témoin, **54 fichiers, octet pour octet identiques** :
  l'arbre rendu avant la première ligne écrite, `diff -r` contre celui d'après ;
* la sortie de `regie check` sur le témoin, **identique ligne pour ligne** ;
* le fragment du pack + le schéma du moteur **== le schéma de 0.43.1, valeur
  pour valeur** (une comparaison de valeurs, pas de texte) ;
* la suite : **462 tests au vert**, 9 min 07 en podman (456 à 0.43.1 : six neufs — le quatrième crochet, ses deux refus, le dossier qui porte plus d'un module et son import qui ne sort pas du dossier, les mots que le pack donne à la maison ; `moves_colour` a suivi son code).

**Et pas de photographie.** Une réécriture qui doit prouver qu'elle n'a rien
déplacé est exactement ce à quoi sert une photographie (0.43.1) — mais de
l'autre côté d'une photographie il y a du code que le produit NE FAIT PLUS
TOURNER, et ici il tourne, mot pour mot, depuis un autre dossier. Une réplique
de code vivant n'est pas une preuve, c'est une copie : la règle de V12,
appliquée à V14. La preuve est le `diff` ci-dessus, faite une fois, à
l'atterrissage.

**Une seule sémantique change**, et elle est dite ici : les formes sont
désormais le mot du pack fx. Une maison qui écrit `fx.palettes.…life.shapes`
sans activer le pack `fx` n'a plus de formes du tout, et son `check` le lui dit.
Les deux maisons qui existent portent le pack.

**Ce qui reste dans le moteur et pourrait suivre :** `hands.py` lit encore
`packs/hands/behaviours/` depuis l'arbre du moteur, et les profils de gestes de
chaque modèle de télécommande sont chez lui. Le pack `hands` est le prochain
candidat, sur exactement le chemin que fx vient d'ouvrir.

## 0.43.1 — une photographie se déclare (2026-09-08)

**V12 de l'audit.** La suite mélangeait deux choses depuis deux versions sans
rien dire : un **test**, qui dit ce que le produit doit faire AUJOURD'HUI, et
une **photographie**, qui dit ce qu'il FAISAIT — de l'autre côté du `assert`,
une réplique de code que le produit a supprimé, gardée le temps que la
réécriture qu'elle garde soit crue, et le jour où elle part la maison ne perd
aucun comportement. `tests/frozen_0_41.py` était posé au milieu de trente-huit
tests ordinaires ; V8a puis V8b en avaient rajouté. Rien ne disait lequel
était lequel, et les deux se ressemblent de loin alors qu'ils valent le
contraire : un test rouge, c'est une maison cassée ; une photographie rouge,
c'est une réécriture qui a déplacé une valeur qu'elle jurait de ne pas
toucher.

**La marque.** `@pytest.mark.photograph`, déclarée dans `pyproject.toml` sous
`--strict-markers` — une faute de frappe est une erreur de collecte, pas une
photographie gardée par accident une fois de plus. `pytest -m photograph` est
la liste de tout ce que la suite tient encore contre un dessin mort ;
`pytest -m "not photograph"` est le produit tel qu'il est.

**Et la suite se tient elle-même à la règle** (`tests/test_photographs.py`,
six vérifications, chacune prouvée rouge sur une casse volontaire) : un test
qui lit un module `frozen_*` porte la marque, et un test marqué en lit un — la
marque n'est jamais une décoration et une photographie n'est jamais muette ;
une photographie dit dans sa docstring ce qu'elle garde, ce qui est ce qui dit
au lecteur quand elle peut partir ; `src/` n'importe jamais un oracle ; un
module gelé ne définit aucun test ; et **il ne porte que ce qu'une photographie
compare encore**.

**Ce que cette dernière règle a trouvé :** `frozen_0_41` avait grossi de trois
morceaux que plus rien ne comparait — `jinja_day`, `helper_palette_jinja` et la
table min/max/pas des vingt et un helpers, plus lus depuis le jour où ils ont
été gelés. Du poids mort dans le seul module dont tout le travail est d'être
comparé : un oracle contre lequel personne ne tient rien n'est pas une preuve,
c'est une copie. 343 → 274 lignes.

**Un test coupé en deux.** `test_the_avoided_arc_may_wrap_through_zero` était
les deux à la fois : il vérifiait l'arc évité qui passe par zéro (vivant) ET
rendait le template gelé (mort). Marqué en bloc, `-m "not photograph"` aurait
laissé tomber une garantie vivante. Il est coupé : le test dit seul ce que le
produit doit encore faire le jour où la photographie partira, et
`test_a_wrapped_arc_draws_what_the_template_drew` porte la marque.

**Ce qui n'est PAS une photographie**, et que la marque sépare : une donnée
ancienne lue par du code actuel (un manifeste de la forme que 0.31 écrivait,
une mémoire de rechargement de 0.28) est un comportement que le produit doit
toujours avoir — supprimer ces tests-là casse une vraie maison sur un vieil
arbre. Et une version dans une docstring (`0.17:`, `0.28:`) dit quand le
comportement est arrivé, pas qu'il est parti.

La règle est dite une fois pour un lecteur, dans le README
(« A test, and a photograph »). Rien de rendu ne change : **456 tests au vert
en 8 min 45** (422 fonctions dans 30 fichiers), dont **huit photographies
venant de quatre fonctions** — `pytest -m photograph`, 23 s.

## 0.43.0 — les règles du jour sont un document, et le fichier redevient la parole (2026-09-08)

**V8b de l'audit, troisième et dernière marche de H51.** Les règles du jour —
les poids des harmonies, le quart évité, la saturation, la courbe de niveau,
l'éparpillement, les vives, la vie — c'étaient **vingt et un helpers** rendus
dans le package, semés depuis `fx.yml` à chaque converge et suivis un par un
par la règle de V4 sous la forme d'un GROUPE, le seul de tout le moteur. Ce
sont **un document** du même store que les palettes gardées
(`.storage/regie.palettes`, clé `rules`), écrit dans la forme même du fichier,
et le groupe n'existe plus.

**L'état ordinaire, c'est l'absence.** Tant qu'aucune main n'a bougé un
curseur, il n'y a pas de document du tout : la maison porte ce que disent les
fichiers, le converge dit « follows the files » en trois mots et n'écrit rien.
La première main qui touche un curseur dans l'Atelier écrit le document ; le
converge le nomme « edited on the phone, kept — not yet pulled » ; `regie pull
home.yml palettes` pose les règles dans `palettes.today` **clé par clé** — une
règle que personne n'a bougée garde la ligne du fichier, son commentaire, son
orthographe, et une règle remise au silence est RETIRÉE au lieu d'être écrite
à plat ; le converge suivant libère le document et la maison suit de nouveau
les fichiers.

**La graine vit DANS le document, et c'est une décision.** La graine d'une
palette gardée est définitionnelle : les fichiers la portent ou ne la portent
pas. Les règles, elles, sont TOUJOURS déclarées par les fichiers — la même
lecture aurait dit « à la main » à chaque curseur bougé. Le document porte
donc la parole des fichiers **telle qu'elle était quand la main s'en est
écartée**, frappée une fois à la naissance et jamais réécrite : c'est la
troisième lecture que la règle de V4 demande, et elle voyage avec la chose
qu'elle décrit. Un curseur bougé après que le fichier a bougé dit « les deux
ont bougé », pas « le téléphone a raison ».

**Le cerveau lit `regie: palette:` une fois au démarrage**, et un converge qui
change le package le redémarre avant que le hook du pack ne tourne. Si ce
n'était pas le cas, l'étape le DIT (« the brain has not read the files' rules
yet ») au lieu de prétendre que la maison suit un fichier que personne n'a lu.

**Une porte de plus, la cinquième :** `regie/palettes/rules`. Avec un bloc,
elle écrit le document ; **sans bloc, elle le libère** — c'est
« Suivre les fichiers » sur la carte, et c'est ce que fait `regie push
home.yml palettes`. `regie/palettes/list` rend les règles vivantes, la parole
des fichiers et la graine à côté, pour que l'onglet dise laquelle des deux la
maison porte. L'Atelier ne touche plus **aucun** helper des règles : il ne lui
reste que les cinq commandes de la famille.

**« Change à » reste un helper**, parce que c'est une règle ET une des cinq
commandes de la famille, sur le tableau de bord. C'est un knob à lui seul
maintenant, avec sa propre feuille (`palettes.today.turns`) — le groupe de
vingt et un auquel il appartenait est parti, et une mécanique générale a
remplacé le cas particulier.

**LA PREUVE, DE LA MÊME FORME QUE CELLE DE V8a.** `tests/frozen_0_41.py`
garde maintenant les DEUX moitiés de l'ancien chemin telles quelles :
`rule_seeds`, la projection d'un bloc de règles sur les vingt et un helpers,
et le Jinja du capteur de 0.41 qui les LISAIT. La suite sème les helpers
depuis un bloc de règles, rend ce capteur, et le tient contre le tirage que le
composant fait aujourd'hui depuis le document — **octet pour octet, sur dix
ans de jours et deux tirages**, et une règle bougée bouge le tirage de la même
façon des deux côtés. Le trajet complet est déroulé dans `test_pull.py` : pas
de document → une main → gardé → `regie pull` → libéré → les deux ont bougé →
`regie push`.

**Un signe gardé quand la part des jours est à zéro.** L'ancienne forme
jetait `life` dès que la chance tombait à 0 et les formes choisies étaient
perdues ; elles restent nommées maintenant, éteintes (`draw` ne les tire
jamais : `lf * 100 < 0` n'est jamais vrai). Une famille qui coupe les signes
une semaine n'a pas à les rechoisir.

**LE COMPTE : la plomberie propre de la palette passe de 31 à DIX** — les cinq
commandes de la famille, le tirage derrière « Une autre », les trois
automatisations et le capteur du composant. Deux cents entités portaient le
mot *palette* avant 0.42. Le composant passe en **0.4.0**.

**La porte refuse ce que le fichier se ferait refuser.** Le déroulé en direct
a trouvé le trou : l'Atelier acceptait un poids (`libre: 4` avec un quart évité
qui ne laisse que 175°) dont `check` ne veut pas, et la maison le portait
jusqu'à ce qu'un converge échoue. Les harmonies et l'arc sont dits UNE fois,
dans le composant (`rules_refusal`), et `check` les lit de là : la porte répond
maintenant `invalid_format — the avoided arc leaves 175° and the widest harmony
wants 220°` et n'écrit rien. Le trou existait déjà avec les vingt et un helpers
— il part avec eux.

Avec : les vingt-deux mots que cette marche rend orphelins quittent les deux
fichiers de langue (`palette_rules`, les dix-neuf `rule_*`, `alive_all`,
`store_shapes`), et les sept que 0.42 avait laissés derrière avec eux
(`palette_slot`, `palette_try`, `palette_add`, `palette_name`, `alive_none`,
`life_none`, `life_like`). Trois mots nouveaux : `atelier_follow`,
`atelier_moved_note`, `atelier_files_note`. `regie palette --root` qui trouve
un DIFFER dit maintenant si les règles ont été bougées sur le téléphone, au
lieu de laisser un écart qui se lit comme un bug d'arithmétique.

## 0.42.1 — l'Atelier se redessine quand la main touche un document (2026-09-07)

Une modification d'un document ne fait bouger aucune entité, donc rien ne
redemandait à la fenêtre de se redessiner : le blanc choisi et « toutes »
restaient affichés sur l'ancienne valeur jusqu'au prochain écho de la maison.
La fenêtre se redessine maintenant sur ces deux gestes comme elle le fait
déjà sur les formes de vie, et un store qui ne répond pas le DIT au lieu de
se montrer vide.

Avec : les dix-neuf mots que 0.42.0 a rendus orphelins sont retirés des deux
fichiers de langue (`palette_kept`, `palette_names`, `palette_new_name`,
`atelier_full`, les douze `store_*` des cases). Un mot qui ne nomme plus rien
est une référence pendante.

## 0.42.0 — une palette gardée est un document, et le tirage n'est écrit qu'une fois (2026-09-07)

**V8a de l'audit, deuxième marche de H51.** Une palette gardée sur le
téléphone, c'étaient **dix-sept helpers dans une case numérotée**, huit cases,
plus le tirage du jour **écrit deux fois** : en Python pour `regie palette`, et
en Jinja — deux cents lignes que le moteur générait — pour
`sensor.house_palette`, les deux tenues d'accord par un test sur dix ans de
jours. Deux cents entités portaient le mot *palette* dans le cerveau.

**Les palettes gardées sont des documents** dans le store du composant
(`.storage/regie.palettes`), écrits dans la forme même du fichier (`band`,
`level`, `alive`, `life`) : `regie pull` en pose un dans `fx.yml` tel quel, et
le capteur les lit par la même porte qu'une palette nommée dans le fichier.
Plus de plafond, plus de case, plus de helper fantôme après une suppression,
plus rien à semer au converge. L'Atelier les lit et les écrit par **quatre
commandes websocket** — `regie/palettes/list · save · delete · random` —
derrière « Nouvelle », « Enregistrer sous », « Supprimer » et « Au hasard ».

**Le tirage n'est écrit qu'une fois.** Il vit dans le `palette.py` du
composant : le cerveau l'importe comme un de ses modules, le moteur le lit
**par chemin** (`regie.component`, le chargeur des hooks de pack, 0.38).
`sensor.house_palette` est le capteur du composant, son état la SOURCE que le
select nomme, ses attributs la palette, le mot affiché et **les tirages de
chaque pièce** — que le script d'une ambiance lit à la clé que le rendu a
frappée, au lieu de refaire l'arithmétique en Jinja. Le select tient ses
options du composant (l'automatisation « les noms » part avec le reste).

**La preuve, des deux côtés.** `tests/frozen_0_41.py` garde les générateurs de
0.41 tels quels, et l'arithmétique restée dit **octet pour octet** ce que celle
qui est partie disait, sur dix ans de jours et deux tirages — pour le jour
comme pour les tirages de pièce. Sur le cerveau, `palette_proof.py` (le-squat)
écrit la valeur du capteur pour onze tirages avant la marche et la relit après.

Ce qui reste des helpers : **les cinq commandes de la famille** — le select,
« Change à », « Une autre », « Repeint les pièces », l'interrupteur « Palette du
jour » — et **les règles du jour**, que V8b déplacera dans le même store.

**En montant depuis 0.41 :** une palette encore gardée dans une case au moment
de la marche part avec les helpers (le store commence vide, et les cases sont
retirées comme orphelines). `regie pull home.yml palettes` AVANT la montée la
pose dans `fx.yml` — c'est la porte qui existe pour ça. Sur la maison où c'est
né les huit cases étaient vides, lu en direct avant de commencer.

**Le piège lu à la source :** Home Assistant fusionne la config d'un package
**récursivement** et passe **chaque liste** par `cv.remove_falsy` — `avoid:
[0, 60]` serait arrivé `[60]` et `alive: [0, all]` serait arrivé `[all]`, sans
une ligne d'erreur nulle part. Le bloc `regie: palette:` est donc **un scalaire
JSON** (un bloc littéral, qui se lit encore), que le composant parse lui-même.

Trouvé à côté : le tirage d'une pièce prenait son `alive` des règles du
FICHIER même quand une palette nommée était en force ; il le prend maintenant
de la palette en force, comme il prenait déjà son éparpillement.
`controls.palette: { keep: N }` ne borne plus rien — `check` le dit, `palette:
true` suffit.

## 0.41.2 — un rôle qui ne tient qu'une ampoule EST cette ampoule (2026-09-07)

Un rôle qui ne tient qu'une lampe reste un groupe pour Home Assistant
(`light.<pièce>_<rôle>`) et n'est le *thing* de personne, donc le marcheur le
prenait pour un groupe et lui donnait le rung le plus lent — la console du QG,
une TRÅDFRI E27, marchait à la boucle avec sa transition (≈ 1 440 lignes de
recorder à l'heure via l'état optimiste de Zigbee2MQTT) pendant que six
ampoules du même modèle prenaient des jambes à trois mètres d'elle. Le seul
marcheur du `ha` de la maison, et le seul par erreur.

Un groupe qui ne tient qu'une ampoule EST cette ampoule : l'ordre part à sa
porte à elle, et l'entité de groupe suit. 24 marcheurs Zigbee, 17 Matter, 0 sur
le rung générique.

## 0.41.1 — un groupe prend le backend de ses membres (2026-09-07)

0.41.0 a fait taire les ampoules Matter et laissé passer les GROUPES. Un
marcheur peut viser un RÔLE — `light.<pièce>_<rôle>` —, qui n'est le *thing*
de personne : il tombait sur le rung générique, avec sa transition, et un
groupe de Govee raconte chaque degré exactement comme un Govee. Lu en direct :
le ruban des étagères du QG marchait à **2,9 changements d'état par seconde**
(1 014 lignes en cinq minutes, avec ses deux groupes en écho) pendant que le
couloir, lui, était déjà passé à 0,32/s.

Un groupe dont toutes les lumières sont Matter (ou Thread) est un marcheur
Matter : pas à pas, sans transition. Une seule Zigbee parmi elles et le groupe
garde le rung le plus lent avec sa transition — un groupe se parle par Home
Assistant, et une ampoule sans rampe à elle a besoin de la transition pour que
ce soit un mouvement.

## 0.41.0 — une ampoule qui raconte ses pas n'est pas priée de marcher (2026-09-07)

Une jambe est UN ordre parce que l'ampoule bouge ensuite **en silence** : une
TRÅDFRI ne remonte rien pendant qu'elle tourne, et c'est toute l'économie du
marcheur. Une ampoule **Matter** fait l'inverse — elle annonce chaque ~1,5°
parcouru, et **chacune de ces annonces est une ligne du recorder qui ne
contient que le mot `on`** : le domaine `light` ne garde ni la luminosité ni
la couleur (déjà su depuis « Garder »), donc la ligne est vide de sens. Lu en
direct sur le couloir : un Govee en train de marcher écrivait **692 lignes en
cinq minutes**, toutes identiques (`on`, `{"friendly_name": "Plafond 1"}`),
pendant que le cerveau ne lui envoyait que 149 commandes à l'heure.

**Mesuré sur l'ampoule, même arc, même durée** (140° en 50 s, un H6008) :
un ordre avec une transition de 50 s = **91 changements d'état** ; vingt ordres
de 7° **sans transition** = **20**, un par ordre. **4,5 fois moins.**

Donc : une ampoule qui raconte son mouvement n'est pas priée de bouger — elle
est **pas à pas**, au plancher de la marche (la granularité que l'œil a réglée
à H42-r, celle de la boucle d'avant), et **sans transition** : c'est la rampe
qu'elle raconte. Sa propre électronique lisse chaque pas (le H6008 rampe à
chaque changement, lecture du dossier arcade). Le Zigbee garde sa jambe, qui ne
coûte toujours rien.

`stepped()` et `ramps()` dans l'arithmétique du marcheur, testés ; le pont de
Matter perd son « premier ordre dit deux fois » (un pas toutes les 2,5 s le
rend inutile).

## 0.40.0 — une ampoule de couleur est déclarée avec tout ce qu'elle sait dire (2026-09-07)

Zigbee2MQTT ne nomme à Home Assistant **qu'un seul** mode de couleur par
lampe, et nomme `xy` dès que la définition le cite en premier — ce que font
toutes les ampoules couleur IKEA (son `homeassistant.js`, lu à la source).
Tant que rien ne parlait teinte c'était un détail ; **le marcheur parle
teinte** (`moveToHue`, 0.39), et le cerveau refusait alors le mode que
l'ampoule annonçait : `Invalid color mode 'hs' received`, une ligne à chaque
entrée en mode teinte, sur chaque ampoule qui marche et sur le groupe de sa
pièce (103 lignes sur dix entités, lues en direct).

**Une ampoule couleur est désormais déclarée avec TOUS les modes qu'elle peut
annoncer** — `xy`, `hs`, `color_temp` — par la surcharge de découverte que
Zigbee2MQTT accepte par appareil (il la recopie telle quelle) et que Home
Assistant valide (seuls ONOFF, BRIGHTNESS et un WHITE seul ne se combinent
pas, son `light/__init__.py`). Quel que soit le mode annoncé, il est accepté :
l'avertissement n'a plus d'où venir. Le groupe de la pièce est déclaré pareil,
puisqu'il annonce ce que ses membres annoncent.

**Ce que ça change pour la lumière.** Home Assistant passe `hs_color` tel quel
dès que `hs` est supporté, donc la couleur arrive chez Zigbee2MQTT en teinte
et saturation : envoyée en `moveToHueAndSaturation` à une ampoule dont le
convertisseur porte la teinte (la E27 LED2109G6 — fin de l'aller-retour par xy
que H42-r pointait), et **convertie en xy par Zigbee2MQTT, avec la correction
de gamut de cet appareil**, pour une qui ne la porte pas (le GU10 LED2110R3 —
lu à la source, `toZigbee.js` : « convert RGB/HSV to XY color mode »). Les
deux atterrissent ; rien ne casse.

La liste des modèles est celle du produit, pas d'une maison : elle recopie ce
que les définitions de Zigbee2MQTT disent d'un modèle. Un modèle absent garde
`xy`, le comportement d'aujourd'hui. `check` nomme ce qui la porte — jamais en
silence.

## 0.39.3 — un fantôme qui n'est pas le nôtre est une note (2026-09-07)

Le docteur appelait « fantôme » toute entité `unavailable` que le registre
garde et que rien ne fournit (`restored`) — et il est ROUGE, ce qui fait
échouer la pièce. Lu en direct après le premier redémarrage du marcheur :
`select.hood_functional_light_color_temperature` porte cette marque chaque
fois que Home Connect démarre pendant que la hotte n'annonce pas ce réglage
(sept des seize entités de cette entrée étaient indisponibles, celle-là seule
sans fournisseur dans la session). **Chaque converge qui redémarre le cerveau
échouait donc sur une ligne de registre que la maison n'a jamais créée et que
`apply` n'enlèvera jamais** — sa règle d'orphelin ne touche que les nôtres.

Le docteur sépare désormais les deux, en lisant le registre : **les nôtres**
(un identifiant `regie_`, ou un domaine d'objet que la maison rend — script,
helper, counter) restent **rouges**, c'est la règle de 0.17 et les 36
fantômes de sa première lecture ; **celles d'une autre intégration** sont une
**note** qui les nomme toutes et dit quoi en faire. La ligne est toujours
dite ; la pièce ne meurt plus dessus.

## 0.39.2 — « indisponible » n'est pas « éteinte » (2026-09-07)

La preuve du redémarrage, lue en direct : le cerveau revient à 13:46:39, la
seconde d'après **chaque ampoule de Kowloon lit `unavailable`** (sa radio n'a
pas encore répondu — 35 s), le marcheur y voit « toutes éteintes », applique la
règle de 0.25.5 et **éteint son propre interrupteur ↻**. La marche ne reprend
pas. La même lecture tuait une marche au démarrage de son AMBIANCE : le script
peint les ampoules puis lance la marche, et leurs états n'ont pas encore
rattrapé la peinture (observé aussi sur 0.38, avant ce chantier — la boucle
rendue portait la même faute).

**La règle relue :** une marche se termine quand chaque ampoule de l'ambiance
est vraiment `off` — la main l'a éteinte. `unavailable` ou `unknown` n'est pas
une main : c'est une ampoule qui ne répond plus, ou un cerveau qui revient et
ne sait pas encore. Et le minuteur d'un marcheur reste armé même quand son
ampoule n'est pas allumée : le rapport `on` est le chemin rapide, la frontière
de la jambe suivante celui qui rattrape une ampoule revenue sans qu'on
l'entende. Une ampoule éteinte n'est toujours jamais peinte.

## 0.39.1 — le composant dit ses services (2026-09-07)

Un composant qui enregistre un service et n'embarque pas de `services.yaml`
écrit une erreur à chaque démarrage (`Failed to load services.yaml for
integration: regie`, lu en direct sur le cerveau au premier converge de 0.39.0)
et laisse le service sans nom dans le sélecteur de l'interface. Le fichier
part donc avec le composant : `regie.walk` et `regie.stop` avec leurs champs,
leurs sélecteurs et leurs défauts.

## 0.39.0 — l'ampoule marche seule (2026-09-07)

L'audit du cerveau, V7 : **une marche est une suite de JAMBES, et chaque
jambe est UN ordre à l'ampoule.** Le banc du midi (trois ampoules, la page
« L'Ampoule marche seule ») a répondu à la condition posée par H50 : la
TRÅDFRI tourne sa teinte toute seule quand on le lui demande dans sa langue —
`moveToHue` avec un `transtime` atterrit sur la teinte exacte, l'ampoule ne
REMONTE RIEN pendant qu'elle tourne, un `off` ou une commande de niveau
arrêtent le mouvement ; la Govee en Matter rampe sur un `transition` et
ignore le niveau. Kowloon envoyait 8 640 commandes par heure ; elle en
enverra environ 250, et les dix-neuf ampoules Zigbee n'écriront plus une
ligne dans le recorder pendant qu'elles marchent.

**Le marcheur vit dans le composant** (H51, *« go for all your reco »*). Le
composant du produit EMBARQUE AVEC TOUTE MAISON désormais : `configuration.yaml`
porte le `regie:` nu qui le charge, et le paquet du Portier fusionne sa clef
dans celle-là (la fusion des paquets de Home Assistant remplit un domaine vide
— lu à la source, `config.py`). Deux locataires : le portier, et le marcheur.

- **`regie.walk`** prend le plan d'une ambiance : l'arc (les nombres d'une
  ambiance, ceux d'une palette nommée, ou LE CAPTEUR relu à chaque jambe pour
  la palette du jour), et un marcheur par ampoule avec son horloge, sa phase,
  son backend et sa porte. **`regie.stop`** termine les marches d'une pièce et
  pose chaque ampoule là où elle est — une jambe en vol vit dans l'AMPOULE et
  continuerait de glisser sous l'ambiance suivante.
- **Un ordre par jambe, par backend** : `moveToHue` + `transtime` en ZCL brut
  par le topic `set` de Zigbee2MQTT (`order: move` bascule sur l'ordre de
  déplacement à un taux entier, ré-ancré à chaque jambe — le repli du GU10 si
  sa rampe aveugle se lit comme un saut) ; `light.turn_on` + `transition` pour
  Matter ; et pour tout le reste **la boucle au plancher, celle d'avant**, que
  `check` nomme désormais à voix haute.
- **L'horloge reste la seule source** : rien n'est stocké, la teinte est la
  même fonction du temps qu'avant (`hue_at` en Python EST `hue_template` en
  Jinja, un test le vérifie jambe par jambe). Un redémarrage en pleine jambe
  la reprend avec un ordre pour ce qu'il en reste ; un rapport `on` ou un
  nouveau niveau la ré-arment (une TRÅDFRI s'arrête sur les deux).
- **Une jambe ne parcourt jamais plus de 170°** (`span`) : `moveToHue` a besoin
  d'une direction non ambiguë, un `transition` Matter prend le chemin court
  quoi qu'on ait voulu, et une bande large comme le cercle demanderait à
  l'ampoule d'aller d'une teinte à elle-même. Baisser `span` raccourcit les
  jambes — c'est le repli que le banc a nommé si l'œil préfère.
- **La main garde son mot** : l'ampoule s'arrête d'elle-même sur un `off`, et
  quand toutes les ampoules d'une ambiance sont éteintes le marcheur éteint
  l'interrupteur ↻. L'interrupteur reste la seule vérité : une marche dont il
  n'est pas `on` ne démarre pas.

Le script `<pièce>_<ambiance>_drift` n'est plus une boucle de quatre-vingt-dix
lignes mais **un appel** ; la boucle de vie (`_life`) reste le script YAML
qu'elle était, une forme par minutes et non par secondes. Nouveau `span:` et
`order:` dans le schéma d'un `drift:`. Onze tests neufs sur l'arithmétique
(`tests/test_walk.py`), les tests du paquet `scenes` relus sur la nouvelle
forme. La version du composant passe à 0.2.0 : un fichier changé redémarre le
cerveau.

## 0.38.0 — le contrat des paquets gagne des crochets Python (2026-09-07)

L'audit du cerveau, V9 : **la forme d'un greffon EST le dossier du paquet.**
Mesuré avant d'écrire une ligne : les douze paquets ne savent dire que six
choses, toutes déclaratives (le nom, `kinds`/`via`, un fragment de schéma,
des gabarits, des cartes, des tests) et aucun n'a jamais porté une ligne de
Python ; tout paquet qui doit RÉFLÉCHIR le fait depuis le moteur, derrière
27 `has_pack()` répartis dans six modules, et 2 551 lignes qui
n'appartiennent qu'à un seul paquet vivent ailleurs que chez lui (`fx.py`
446, `palette.py` 1 301, `hands.py` 596, `look.py` 208) ; `_cross_check` est
UNE fonction de 618 lignes où les questions de `modes`, `fx`, `scenarios`,
`palette` et `assist` se touchent ; quatre paquets sur douze seulement
portent un `schema.json` — les mots des huit autres (`fx:`, `scenes:`,
`modes:`…) sont dans le schéma de base ; et `services:` est un champ mort,
déclaré sur la classe, lu par personne.

**Le contrat.** Un dossier de paquet peut nommer UN module Python à côté de
son `pack.yml` — `hooks: hooks.py`, une déclaration : un `.py` égaré dans un
dossier ne tourne jamais. Le moteur l'appelle aux trois endroits qu'il a
toujours eus pour un paquet :

- `check(house)` → `(errors, warnings, hints)`, après les mots du moteur,
  dans l'ordre des `packs:` de la maison ; le paquet écrit son propre
  préfixe, le moteur n'en ajoute aucun.
- `context(house)` → des noms pour les gabarits, fusionnés À PLAT
  (`fx_scripts`, pas `packs.fx.scripts`) : aucun gabarit ne change quand un
  cas d'usage sort du moteur pour rentrer chez lui. Deux paquets qui
  réclament le même nom, ou un paquet qui réclame celui du moteur : refus au
  rendu, jamais un écrasement silencieux dans le cerveau de la famille.
- `apply(conductor)` → `conductor.step(...)`, après les pas du moteur, la
  websocket ouverte sous la main (`conductor.ws`).

Chacun est facultatif. Le module est importé UNE fois, **par son chemin** —
les paquets sont livrés en données (aucun `__init__.py` sous `packs/`) et un
paquet de maison vit entièrement hors du moteur installé : un seul chargeur
pour les deux, et un paquet de maison est un greffon aux conditions exactes
du produit. Le `HouseError` d'un crochet est la parole du paquet et passe tel
quel ; toute autre exception est renommée avec le paquet qui l'a levée — la
famille ne rencontre jamais une trace d'appels.

**Ce qu'un crochet a le droit de posséder.** Il POSE ce qui s'en va avec les
fichiers rendus du paquet (les réserves de `palette` sont des assistants que
le manifeste retient déjà). Il ne peut pas posséder ce qu'il faut DÉPOSER une
fois le paquet parti — une ressource Lovelace, une entrée de configuration :
un paquet qui n'est plus dans `packs:` n'est jamais chargé, et du code qui ne
tourne pas ne défait rien. Ceux-là restent au moteur (`resources()`,
`entries()`) ; c'est pour cette raison, trouvée en le faisant, que la
ressource de l'Atelier n'a pas bougé.

**Un dossier de paquet est du code**, et c'est écrit : il tourne dans le
processus du moteur, en root sur le cerveau, le jeton du chef d'orchestre à
portée. Charger un tel paquet, c'est faire à son auteur exactement la
confiance qu'on fait au moteur. Pas de bac à sable — un faux serait pire que
la phrase ; ce que le moteur fait à la place, c'est les NOMMER avant qu'ils
tournent (`regie check` marque `+hooks` dans sa ligne de paquets, `regie
packs` imprime le fichier).

**Les deux premiers utilisateurs, déplacés dans la même version** — une
mécanique sans usage réel n'est pas prouvée : `packs/fx/hooks.py` prend le
`check` de fx (le backend, `enable`, la forme qu'une histoire nomme) et son
`context` (`fx_scripts`, que seul son propre gabarit lit) ; le compilateur
`src/regie/fx.py` suivra avec le reste du paquet (V14). `packs/palette/hooks.py`
prend `Conductor.palette_slots` — les réserves réglées à chaque convergence.
**Le rendu de la maison témoin est identique octet pour octet** avant et après
le déplacement (48 fichiers, le manifeste et les fichiers 0600 compris). Les
pas des réserves arrivent maintenant à la FIN de `apply`, après `orphans` :
une réserve dont la maison ne rend plus l'assistant est retirée avant d'être
lue, au lieu d'être annoncée « pas encore rapatriée » juste avant de
disparaître.

Dix-huit tests sur la mécanique, écrits par un paquet de MAISON (le `chalet`
du témoin — ce qu'une maison a le droit de faire est exactement ce que fait
un paquet du produit) : les trois crochets, un fichier non déclaré qui ne
tourne pas, un fichier déclaré absent, un chemin qui sort du dossier, un
module qui ne s'importe pas, un crochet qui lève, un `check` qui répond la
mauvaise forme, un `context` qui répond autre chose qu'un dictionnaire, un
nom réclamé par deux paquets, le nom du moteur réclamé, `+hooks` dans la
ligne de `regie check`.

## 0.37.0 — une porte pour les deux verbes (2026-09-07)

La porte standard de la voix chez Le Squat : les oreilles et la bouche
derrière UN serveur Wyoming — le pont `wyoming_openai` devant une porte à
la forme OpenAI (LocalAI), qui annonce la reconnaissance ET la synthèse
depuis une seule adresse. `assist.voice` prend sa forme à une adresse,
`voice: { url: tcp://…, voice: … }`, à côté de la forme à deux portes de
0.34 (le schéma prend l'une ou l'autre, jamais un mélange) ; la maison lit
les deux en une liste de portes, chacune avec les verbes qu'elle sert.
`apply` fait UNE entrée wyoming pour une porte à deux verbes (l'étape
`entry wyoming voice` — l'intégration du cerveau charge la plateforme stt
et la plateforme tts depuis une même entrée, lu dans sa source), lit dans
le registre l'entité de chaque verbe qu'elle porte (le titre est le mot du
serveur, `openai` pour le pont, jamais deviné) ; chaque verbe se souvient
de son entrée et de l'adresse où elle fut faite, si bien qu'une maison qui
replie ses deux portes en une voit ses deux entrées d'avant refaites en une
(un verbe qui a déménagé perd son entrée, la porte est faite une fois, les
deux verbes s'en souviennent). Sans mémoire, l'entrée adoptée est celle qui
porte déjà une entité de chaque verbe de la porte. Le double apprend un
serveur qui annonce les deux. Au passage : un refus du schéma sur un
`oneOf` dit ce que chaque branche voulait (« 'tts' is a required property »
reste lisible pour des oreilles sans bouche). Deux tests neufs, un test du
pack étendu.
## 0.36.1 — le recorder ne garde pas une ampoule : le journal, si (2026-09-07)

Lu en direct à la première preuve de 0.36.0 : l'appui de « Garder » lu
« follows the files » alors que le plafond venait de passer de 30 à 45 %. Le
recorder de Home Assistant 2026.8 ne tient d'une lumière que `friendly_name`
— le domaine `light` marque `brightness`, `color_mode`, `color_temp_kelvin`
et les couleurs comme NON ENREGISTRÉS (`_entity_component_unrecorded_attributes`,
lu dans la source du conteneur) ; l'historique rend une ligne sans niveau, et
la sonde d'avant le build avait lu des ampoules éteintes (un `None` qui ne
disait rien). **Le geste ne change pas, la trace change de place :** le pack
`scenes` rend, à côté du bouton, UNE automatisation par pièce
(`regie_<pièce>_keep`) — l'état du bouton bouge → `logbook.log` sur le bouton
lui-même, une ligne dont le message est ce que la pièce porte
(`input_select.<pièce>_look`) et ce que chaque lumière fait à cet instant
(`[entité, état, brightness, color_mode, color_temp_kelvin, rgb_color]`,
`room_lights(area)` exposé au rendu). Le journal garde la ligne les jours du
recorder et la rend par l'API filtrée sur le bouton (`look.py`, `keep_line`
remplace `states_at`) ; le chef d'orchestre y lit l'ambiance ET les lumières
— plus de lecture d'historique du tout. Une ligne absente (un appui plus vieux
que les jours du recorder, ou l'automatisation pas encore rendue) : « the
logbook holds no line for it — nothing to write ». Le double de test apprend
le journal (`FakeHA.logbook`) ; un test lit l'automatisation rendue dans le
paquet du témoin (le déclencheur, l'action, chaque lumière dans le gabarit du
message).

## 0.36.0 — « Garder » : une ambiance réglée sur le téléphone, rapatriée (2026-09-07)

L'audit du cerveau, la suite de V5 (H50, deuxième réponse) : la QUATRIÈME
SORTE de la règle de ce que le téléphone possède (0.33). Régler une ambiance
se faisait au portable : un chiffre dans le fichier, une convergence, un
aller-retour dans la pièce, et la pièce est pourtant le seul endroit où juger
une lumière. **Un bouton par pièce, « Garder »** (`input_button.<pièce>_keep`,
sur la page Réglages de la pièce, rendu par le pack `scenes` pour toute pièce
qui rend une ambiance) : on prend une ambiance, on règle les ampoules dans le
panneau lumière de Home Assistant lui-même (le dernier échelon est à l'outil,
§1.12), on appuie. **Le bouton EST l'enregistrement** : son état est l'instant
de l'appui, et le recorder garde déjà la luminosité et la couleur de chaque
ampoule pendant ses jours — le chef d'orchestre lit, à cette seconde, les
lumières de la pièce et l'ambiance qu'elle portait (`input_select.<pièce>_look`)
dans l'historique (`look.py`, `states_at` : ce que le recorder n'a pas d'aussi
vieux est lu tel quel quand ça n'a pas bougé depuis), et les PROJETTE sur la
forme de l'ambiance (`pull.py`, `look_shape` · `project`) : un `on` s'accorde
avec toute ampoule allumée, une luminosité à un point près garde le chiffre
du fichier, une température dans le mot de la maison garde le mot, une clé que
l'ambiance ne nomme pas est laissée tranquille, une transition tient. Les
trois lectures et les mêmes mots : les FICHIERS = l'ambiance résolue de la
pièce, le TÉLÉPHONE = la projection, la MÉMOIRE (`.regie/looks.json`) =
l'appui réglé et les ambiances des fichiers à la dernière convergence qui a
réglé la pièce — rafraîchie à chaque convergence sans appui en attente, jamais
pendant qu'un attend (un fichier qui bouge entre-temps = une main). Une ligne
par pièce quand quelque chose est gardé : `kept 09-07 09:12 UTC — edited on
the phone (lamp brightness 10 → 20), kept — not yet pulled`, puis « follows
the files » une fois ; rien sinon. **`regie pull home.yml looks`** écrit les
rôles qui ont bougé dans le `scenes:` de la pièce elle-même (les ambiances de
la maison ne sont jamais touchées — la pièce dit ce qui diffère, 0.35), tels
que les ampoules les lisent, repliés par place (`look.py`, `fold_role`) ; une
ambiance que la pièce n'écrivait pas est ajoutée LÀ OÙ L'ORDRE DE LA PAGE ET LA
MARCHE DES FLÈCHES RESTENT (au-dessus de la première ambiance écrite qui la
suit — `edit.py`, `set_leaf(before=)`) ; un `true` devient la ligne du rôle
qui a bougé ; `on` / `off` s'écrivent nus (`edit.Word`). `regie push home.yml
looks` règle un appui que les fichiers doivent gagner. Un appui pendant que la
pièce portait `off`, une ambiance de la palette ou qui marche, ou un appui plus
vieux que les jours du recorder, n'écrit rien et dit pourquoi, une fois. Le
double de test apprend l'historique (`FakeHA.history`). Cinq tests neufs, le
rendu du témoin : le bouton et sa ligne, rien d'autre.

## 0.35.0 — les ambiances de la maison, déclarées une fois (2026-09-06)

L'audit du cerveau, la suite de V10 (H50, troisième réponse). Neuf fichiers de
pièce disaient huit fois la même chose : Jour écrit huit fois avec les mêmes
chiffres, Alarme sept fois sans que rien ne l'appelle jamais, l'en-tête de la
Palette du jour sept fois, le même commentaire de six lignes sur le plan dans
huit fichiers — 736 lignes dont un bon tiers de prose collée, et cinq règles
que seul un commentaire connaissait. **Un bloc `scenes:` au niveau de la
maison** (`include: scenes: scenes.yml`, `include.py` + le schéma) : une
ambiance y est déclarée UNE fois, par rôle, et atteint chaque pièce qui a un
rôle qu'elle nomme — pour ces rôles seuls (un rôle que la pièce n'a pas est
retiré ; une ambiance qui ne nomme aucun rôle de la pièce ne l'atteint pas).
La pièce ne dit que ce qui diffère : l'ambiance d'un rôle remplace celle de la
maison pour ce rôle, les clés propres d'une ambiance (`label`, `icon`,
`palette`, `life`…) se fondent clé par clé ; `<ambiance>: false` la refuse ;
`<ambiance>: true` la prend telle quelle, là où la pièce l'écrit. **L'ordre**
(la marche des flèches, la rangée de la page) : une ambiance que la pièce
écrit est à sa place ; une ambiance de la maison qu'elle n'écrit pas suit
l'ambiance de la maison qui la précède, ou ouvre la liste ; l'ordre des
rôles dans une ambiance est l'ordre d'envoi du script, un rôle restitué
garde sa place. Une pièce de parking n'hérite de rien. Résolu au chargement
(`house.py`, `resolve_scenes`) : chaque lecteur voit une carte résolue ;
`check` dit par pièce ce qui vient de la maison et ce qu'elle refuse, et
refuse un `true` sur une ambiance que la maison ne déclare pas (un `false`
sur une inconnue = un avertissement). **Les cinq règles muettes, dites par
`check`** : un préfixe partagé par deux places EST un groupe (une indication
quand `places:` ne le nomme pas ; un avertissement quand toutes les places le
partagent — `arm_1` ferait un groupe égal au rôle) · l'ordre de `looks:` sur
une télécommande est celui de la marche des flèches (`check` l'imprime, avec
« l'ordre du fichier » quand rien n'est dit) · une pièce ne prend part à la
palette du jour qu'avec une ambiance `today` (dit pour une pièce qui rend et
n'en a pas, refusée ou non) · `rooms: all` sur la télécommande de la maison
saute les pièces sans l'ambiance (nommées) · `enable:` absent de fx.yml rend
un script pour chaque forme (le nombre dit). Trouvé à côté : un mode à
`scene: none` (H35) demandait à chaque pièce une ambiance appelée None — une
indication de moins. **La preuve, sur les fichiers du Squat** : le rendu
entier octet pour octet identique avant/après (les 28 paquets, la page du
téléphone, le manifeste — 736 lignes de pièces devenues 468 + 28 de maison),
puis Alarme retirée seule (cinq scripts en moins, rien d'autre), puis une
ambiance neuve d'une ligne au niveau maison rendue dans chaque pièce qui le
peut. Six tests neufs ; le rendu du témoin inchangé.
## 0.34.0 — les oreilles et la bouche : deux adresses, le téléphone a sa pièce (2026-09-06)

Le pack `assist` apprend la voix. **`assist.voice`** nomme deux serveurs
Wyoming par leur ADRESSE — `stt: { url: tcp://… }`, `tts: { url: tcp://…,
voice: … }` — comme le LLM l'est déjà (une capacité est une adresse, jamais
un lieu : docs/ai.md A3-r chez Le Squat, les oreilles et la bouche chacune
dans son conteneur sur un nœud 24/7, jamais dans le cerveau). `apply` fait
une entrée `wyoming` par porte (hôte + port, l'unique formulaire de
l'intégration, lu dans la source du cerveau), s'en souvient avec son adresse
(`.regie/state/assist.json`) : une porte qui a DÉMÉNAGÉ est refaite
(l'intégration n'a pas d'étape de reconfiguration ; les entités renaissent
sous les mêmes identifiants), une porte qui ne répond pas attend et le
pipeline garde ses moteurs ; sans mémoire, l'unique entrée qui porte déjà une
entité de cette sorte est adoptée (un état refait de rien ne fabrique pas de
jumeau). Les moteurs du pipeline sont lus dans le registre — jamais un nom
deviné : le titre de l'entrée est le nom que le serveur se donne
(`stt.faster_whisper` sert Parakeet) —, l'étiquette de langue est celle que
le moteur épelle (`fr` / `fr_FR`, demandée au cerveau), la voix est vérifiée
contre la liste du moteur (une voix qu'il n'a pas attend, en disant ce qu'il
a). **`assist.mics`** : ce qui demande, et depuis quelle pièce quand il n'en
nomme pas — un appareil du registre (le téléphone de l'application compagnon
aujourd'hui, un satellite demain) posé dans sa pièce ; les phrases locales
prennent la pièce de l'appareil (lu en direct le 2026-09-06 : « allume la
lumière » depuis un téléphone sans pièce tombait sur le LLM, qui demandait).
`check` refuse un micro dans une pièce que la maison n'a pas ; le schéma
refuse des oreilles sans bouche. Au passage : une chose `integration:
wyoming` (un satellite) répond le port de son formulaire — 10700 par
convention, `options.port` sinon — là où une ligne avec le seul hôte
bloquait son flow (le double de test a appris le vrai formulaire, et l'a
dit). Dix tests neufs.

## 0.33.0 — ce que le téléphone possède : une règle, un verbe (2026-09-06)

L'audit du cerveau, la suite de V4. Trois mécanismes disaient la même chose
de trois façons : les boutons (`.regie/knobs.json` — semés depuis le fichier
une fois, puis « réglé depuis l'interface, gardé » : l'interface gagnait pour
toujours et rien ne ramenait sa valeur dans le fichier ; un fichier modifié
après coup n'était même pas nommé), l'établi du plan (suit les fichiers ·
modifié, pas encore rapatrié · les deux ont bougé, à la main — `regie plan
pull`) et les palettes gardées (une réserve libérée sur son seul nom quand le
fichier le porte — `regie palette --pull`). **Une règle dans le produit
(`pull.py`)** : une chose que le téléphone peut posséder — un bouton que le
fichier déclare (l'heure d'une période, l'ambiance d'une pièce pour une
tranche du jour, les règles du jour de la palette comme UNE chose), le
brouillon du plan, une réserve de palette — se lit de trois façons (les
fichiers, le téléphone, la mémoire de ce que le chef d'orchestre a écrit en
dernier) et porte un mot à chaque convergence : **suit les fichiers** (la
mémoire rafraîchie — la valeur ramenée par un rapatriement devient la graine,
ce que les boutons de suivi oubliaient) · **le fichier a bougé, le téléphone
non → le fichier mène** (écrit sur le téléphone) · **modifié sur le
téléphone, gardé, pas encore rapatrié** · **les deux ont bougé → à la main**.
Un bouton auquel le fichier ne donne qu'un mot de naissance (un interrupteur
né allumé, le mode de naissance de la maison, le select de la palette) est
celui de la famille dès son premier souffle : semé une fois, jamais suivi,
jamais rapatrié — la règle n'a rien à en dire. **Un verbe, `regie pull
home.yml [knobs|plan|palettes]`**, ramène les modifications du téléphone
dans les fichiers de la maison, **feuille par feuille, chaque autre octet
gardé** (`edit.py` : la valeur d'un chemin de clés remplacée, insérée ou
retirée dans le texte même du fichier — le commentaire de la ligne, son
alignement, les notes de la personne ; un bloc ou une carte en flux, les deux
formes que la maison écrit) : `modes.yml` (`periods.<id>.at`),
`rooms/<id>.yml` (`defaults.<tranche>`, `sun` = la ligne retirée), `fx.yml`
(`palettes.today.<règle>` qui a bougé, une réserve gardée ajoutée comme bloc
sous son slug). Le rapatriement du plan compare la VALEUR du bloc avant
d'écrire : un aller-retour sans rien toucher n'écrit rien. **`regie push
home.yml [kind]`**, l'inverse à la main : les boutons remis depuis les
fichiers, le brouillon ressemé, une réserve que le fichier porte libérée.
Une réserve que le fichier porte AUTREMENT (le téléphone a retouché après le
rapatriement, ou les nombres du fichier ont bougé) attend une main — elle
était libérée sur son nom seul, la retouche perdue. `regie plan push|pull`
et `regie palette --pull` sont retirés (les scripts du laboratoire les
appelaient seuls). La quatrième sorte (V5 : une ambiance réglée dans le
panneau de lumière et gardée) dira les mêmes quatre choses : lire les trois,
décrire le chemin, écrire le téléphone, écrire les fichiers. Neuf tests
neufs ou réécrits.

## 0.32.0 — le docteur au vert : ce qui est rendu, ce qui l'a été, ce qui n'a pas d'entité (2026-09-06)

L'audit du cerveau, la suite de V6 : la première lecture du docteur sur un
cerveau réel a nommé trois rouges, et chacun tenait à une règle du produit —
trois cavaliers, un atterrissage. **`rooms: all` résout depuis ce qui est
rendu**, plus depuis la déclaration (`verbs.rooms_of`) : une pièce dont la
lumière n'est pas encore arrivée déclare ses ambiances et ne rend aucun
script pour elles, et la télécommande de la maison appelait `script.bedroom_day`
et `script.storage_day` sur un cerveau qui ne les avait pas — une réparation
à chaque pression, une ligne rouge pour le docteur. Une pièce qu'une personne
nomme (`room:`, `rooms: [..]`) est tenue à ce qu'elle rend : `check` refuse
le geste qui appellerait un script que le cerveau n'aura pas (la pièce sans
lumière, l'ambiance déclarée que rien ne remplit), au lieu de le laisser
tirer à vide. **Le manifeste se souvient de tout objet YAML** — `objects` et
`objects_gone`, un `domaine.objet` par bloc que Home Assistant cle sur
l'identifiant d'objet (les scripts, les aides `input_*`, les compteurs, les
minuteurs, les horaires) — comme il se souvenait des scripts seuls depuis
0.26.2 : les trente-quatre aides de l'ancienne palette (`atelier`, `perso1..3`,
`try`, `add`) et `script.fx_fire` dormaient dans le registre en `unavailable ·
restored` à travers chaque convergence, sans marque `regie_` pour les dire
nôtres ; le chef d'orchestre retire désormais tout objet de cette mémoire qui
lit `unavailable`, jamais celui d'une personne ni un des nôtres encore rendu
(un manifeste de l'ancienne forme cède ses `scripts_gone`). Un cerveau qui a
connu un fantôme avant ce numéro ne le voit pas dans sa mémoire : on le lui
dit une fois (`objects_gone` complété à la main), il fait le reste. **Une
imprimante n'a pas d'entité en propre** : `ipp` n'expose que des diagnostics,
désactivés par défaut, et la tuile sur `sensor.<id>` que le genre dérivait
était morte depuis le jour où elle a été dessinée — le genre ne dérive plus
rien, l'objet est nommé « sans commande » comme une télécommande, le plan
dessine son icône, et une ligne qui veut une tuile nomme son `entity:`. Le
docteur lit vert, et une flotte qui vivait avec ses rouges connus remet
`regie_doctor_strict` à vrai.

## 0.31.3 — Un alias se lit dans le registre, pas dans sa liste (2026-09-06)

`config/entity_registry/list` ne porte pas les alias (lu en direct, Home
Assistant 2026.8.3) : le pas `assist rooms` de 0.31.2 relisait « aucun alias »
à chaque convergence, réécrivait les 18 et aurait effacé ceux qu'une personne
avait posés. L'alias se lit dans `config/entity_registry/get` (la ligne
entière) ; le faux cerveau des tests liste sans alias, comme le vrai, et
répond au `get`. Une convergence sans rien à faire dit maintenant
`= assist rooms: 62 in their rooms`.

## 0.31.2 — Le portier existe, la tour se lit (2026-09-06)

Trois défauts qu'un vrai cerveau seul pouvait montrer (Home Assistant
2026.8.3, lus en direct après le premier rendu de 0.31.1) :

- **Le portier n'existait pas** : le composant chargeait sa plateforme
  `conversation` par découverte (`discovery.async_load_platform`), et le
  composant `conversation` de Home Assistant n'arme jamais la découverte —
  son `async_setup` garde l'`EntityComponent` sans appeler
  `async_setup(config)` dessus ; le signal mourait sans un mot, et
  `async_setup_platform` refuse (« async_setup needs to be called first »).
  L'entité est maintenant tendue au composant `conversation` comme l'agent
  par défaut de Home Assistant l'est (`async_add_entities`) ; sa ligne de
  registre dit donc `conversation`, et le chef d'orchestre la connaît par son
  identifiant unique (`regie_porter`) — jamais un fantôme, quel que soit son
  état.
- **La tour ne se lisait pas** : un `binary_sensor` REST ne prend pas de
  `json_attributes`, et Home Assistant refusait TOUT le bloc `rest:` pour
  cette ligne (« Invalid config for 'rest' ») — pas de `tower_awake`. La
  ligne est retirée.
- **L'exposition plantait** : la liste `homeassistant/expose_entity/list`
  aplatit le réglage de chaque assistant en un booléen ; le produit (et son
  faux cerveau) lisaient la forme du magasin (`{should_expose: bool}`). Les
  deux formes sont lues ; le faux cerveau parle comme le vrai.
- **« Mets le QG en bleu » ne trouvait aucune lumière** : les groupes de rôle
  exposés n'avaient ni pièce ni nom (`living_room_main`, aucune zone) — l'IA
  ne peut pas relier « Le QG » à ce qu'elle voit. Un pas `assist rooms` place
  chaque groupe et chaque ambiance exposés dans leur pièce (les lignes du
  registre ; les identifiants des fichiers ne bougent pas) et donne aux
  groupes un ALIAS parlé — l'étiquette du rôle (« Plafond »), le mot des
  lumières pour le groupe de la pièce — jamais un second nom : le customize
  du pack lighting affiche déjà « Le QG — Plafond », une chose porte un nom
  (0.10.2) ; les alias d'une personne sont gardés. Lu après : « mets le QG en
  bleu » se règle EN LOCAL par la pièce en 0,2 s (HassLightSet sur les quatre
  groupes exposés du QG) ; « allume le plafond du QG » passe par le portier à
  l'IA, qui appelle HassTurnOn(name Plafond, area Le QG) en 3,3 s.

## 0.31.1 — Le composant voyage avec le paquet (2026-09-06)

Le rendu de 0.31.0 depuis l'étiquette refusait sur le cerveau :
`home-assistant/custom_components/regie/manifest.json: nothing to copy at
…/site-packages/regie/base/components/regie/manifest.json`. Le paquet construit
depuis l'étiquette portait les `.py` du composant (des paquets d'espace de
noms, trouvés par setuptools) mais pas son `manifest.json` : `package-data` ne
nommait pas `base/components/**/*`. La surcouche de développement n'avait
jamais rendu sur un vrai cerveau — 0.31.0 était construit et testé, jamais
posé. Corrigé d'une ligne ; un test lit les globs de `pyproject.toml` et exige
que chaque fichier que le rendu copie tel quel (`plan(témoin)`) et tout
`base/components/` en fassent partie — la leçon de 0.5.1 et 0.12.1 (« une
release porte sa propre épingle ») appliquée aux données du paquet.

## 0.31.0 — Le Portier : Assist devant un serveur qui dort (2026-09-06)

Le pack `assist` branche l'assistant vocal de Home Assistant sur une IA qui
peut vivre sur un hôte ENDORMI — l'étage « plafond » de la maison : une
adresse, un veilleur qui dit s'il est debout, un coup frappé qui le réveille.
Home Assistant n'a pas d'agent de repli (lu dans `pipeline.py` 2026.8.3 : un
agent injoignable finit la chaîne sur `intent-failed`), et une phrase
personnalisée attrape-tout passerait DEVANT chaque commande intégrée
(`best_metadata_key=METADATA_CUSTOM_SENTENCE`) — la réponse de réveil ne peut
donc pas être du YAML. Elle est **Le Portier** : `conversation.porter`, une
entité de conversation du composant propre du produit
(`custom_components/regie`, premier locataire), l'agent de la chaîne. Hôte
réveillé : il passe le tour à l'agent de l'IA DANS LE MÊME journal de
conversation (`async_converse` rentre dans la session que la chaîne a
ouverte : l'historique suit, la ligne de la personne n'est pas doublée, le
flux vers la voix reste branché). Endormi : la ligne de la maison et le coup
frappé par le service que le paquet nomme. Inconnu (le veilleur illisible,
pas de capteur) : il demande quand même et dit l'échec pour ce qu'il est —
un garde bâti sur une sonde qui ment est désarmé.

Le bloc `assist:` — `llm: { url, model }` (l'intégration `ollama` de Home
Assistant : l'entrée à l'adresse, puis la SOUS-ENTRÉE de l'agent avec l'API
Assist, le contexte, l'historique, `think`, une ligne d'instructions ajoutée
au prompt de Home Assistant : des phrases entières dans la langue de la
maison, les couleurs par leur nom anglais dans les appels d'outils) ;
`ceiling: { watchman: { url, target, token }, replies }` (le contrat de Le
Veilleur : `GET /api/targets/<t>` répond `up` sans jeton, `POST …/wake` avec
le bearer que le secret nommé porte — rendu `<nom>_bearer` dans secrets.yaml) ;
`expose: { lights: roles|rooms|all, scenes, also, never }` ; `pipeline: {
name, prefer_local }`. Le pack rend `binary_sensor.tower_awake` (un capteur
REST sur le veilleur, toutes les 30 s, INDISPONIBLE quand le veilleur ne se
lit pas — inconnu, jamais « non » ; jamais un sondage de la porte de l'IA,
qui compterait comme un usage et tiendrait l'hôte debout pour toujours),
`rest_command.knock_ceiling`, et les réglages du portier (`regie: porter:`,
lu au démarrage : un changement redémarre le cerveau ; `rest` et
`rest_command` se rechargent).

`apply` gagne trois pas : **l'agent** (l'entrée `ollama` par le marcheur de
flux, puis la sous-entrée `conversation` par un nouveau marcheur —
`walk_subentry`, la même boucle sous une autre porte, `reconfigure_successful`
= mis à jour ; une réponse peut être une fonction du champ du formulaire,
pour ajouter au prompt suggéré au lieu de le remplacer ; une empreinte des
réponses dans `.regie/assist.json` dit s'il faut refaire, le cerveau ne
rendant pas les données d'une sous-entrée ; le modèle est vérifié sur le
serveur AVANT — Home Assistant téléchargerait des gigaoctets par le cerveau ;
serveur endormi = `waiting`), **ce qu'Assist voit** (le plan de la maison
contre la liste du cerveau : les lumières de chaque pièce et ses groupes de
rôle, jamais une ampoule seule ni un groupe de places ni le groupe du mesh
qui porte le nom de la pièce, les ambiances sous leurs étiquettes, jamais
une marche ni le défaut de la pièce, jamais les ampoules d'une pièce de
rangement, le mode et la palette du jour ; l'interrupteur permit-join d'un
coordinateur caché par règle du produit ; une entité pas encore née attend),
**la chaîne** (« <label de la maison> » dans la langue de la maison, le
portier pour agent, prefer local, préférée ; les moteurs de parole laissés
tels quels pour le pack `voice` ; la chaîne anglaise de Home Assistant
laissée en place). Le composant : `manifest.json`, `__init__.py`
(`regie:` → la plateforme conversation par découverte), `porter.py` (le
verdict, le choix de l'agent par plateforme ou par id, les lignes — sans
import Home Assistant, lu tel quel par les tests), `conversation.py`. Les
lignes par défaut dans les labels (fr, en) ; une maison écrit les siennes.
La maison témoin porte le pack.

La suite : le témoin porte le bloc `assist:` — un pack de plus, un secret
(`watchman_token`), six fichiers rendus (les deux paquets, le composant),
quatre pas d'`apply` — et les tests d'avant comptent ces pas ; aucun test ne
touche le réseau (le serveur de l'IA ne répond jamais dans un test, sauf par
le fixture `models`).

## 0.30.0 — le docteur : le cerveau relu après chaque convergence (2026-09-06)

L'audit du cerveau, quatrième pas (V6). Une convergence disait `changed=0` et
ne disait pas si le cerveau était d'accord avec les fichiers : deux
réparations ouvertes depuis le 4 septembre (une main du Passage appelle
`script.bedroom_day` et `script.bedroom_night`, que rien ne rend) et
trente-quatre aides de l'ancienne palette (`atelier`, `perso1..3`) que le
registre garde en `unavailable · restored` n'ont été vues qu'à l'audit, à la
main. **`regie doctor home.yml`** lit la santé du cerveau après la
convergence, une ligne par vérification, sans rien écrire : chaque unité
active (depuis quand) et le conteneur sur l'image que son unité nomme ; la
version du cerveau contre l'épingle (celle du profil, testée — une épingle
propre à la maison est dite) ; `up` sans rien à faire (ce qui tourne est ce
qui a été rendu) ; la configuration valide telle que le cerveau la lit
(`check_config`) ; chaque entité que les paquets et les tableaux de bord
nomment présente dans le cerveau (un `domaine.objet` dans une valeur ou une
clé, sauf un service du domaine ou le préfixe d'un gabarit) ; aucune
réparation ouverte ; aucun fantôme (une entité que le registre garde et que
rien ne fournit plus, `restored`) ; le maillage sur le courtier et sa fenêtre
d'appairage fermée. À côté du verdict, ce qui vaut d'être su et n'est la
faute de personne, en note : les objets qui ne répondent pas ou que le
cerveau n'a pas, le journal depuis le démarrage (les erreurs les plus
fréquentes), l'enregistreur (la taille du fichier, la session ouverte, si la
dernière session fermée l'a été proprement ou par un kill — `closed_incorrect`
—, combien l'ont été sur la vie du fichier). Une ligne rouge est un
désaccord entre le cerveau et les fichiers : le verbe sort en 1. Une sonde
qui ne peut pas lire le dit (`not read`) et est rouge : l'inconnu n'est pas
vert. Le rôle `brain` de la collection lance le docteur après `apply`
(`regie_doctor`), imprime ses lignes, et en mode strict (`regie_doctor_strict`,
vrai par défaut) fait échouer le jeu sur du rouge, après le rapport — une
flotte qui vit avec un rouge connu le temps d'un atterrissage le met à faux et
lit les lignes.

## 0.29.0 — une release en une commande, le moteur depuis une copie de travail (2026-09-06)

L'audit du cerveau, troisième pas (V3). Une release était onze gestes à la
main — trois marques à monter ensemble (`pyproject.toml`, `galaxy.yml`, le
`regie_version` du rôle `engine`), l'entrée du changelog, le format, la
suite, le commit, l'étiquette, le push, puis chez celui qui épingle sa
version et son image — et quatre releases dans un après-midi en ont fait la
démonstration. **`tools/release.sh <version>`** les fait : les trois marques
montées d'un coup, les vérifications de la CI sur l'arbre qui sera étiqueté
(`no-environment`, `ruff check`, `ruff format --check`, `pytest`), un commit,
une étiquette annotée, un push. Il refuse, avant de toucher à quoi que ce
soit : un arbre sale (les fichiers non suivis compris), des marques qui ne
s'accordent pas (quelqu'un en a édité une à la main), une version qui n'est
pas au-dessus de l'actuelle ou une étiquette qui existe déjà ici ou chez
origin, un changelog dont la première entrée n'est pas cette version, une
branche sans amont ou en retard dessus ; des vérifications rouges remettent
les marques et ne commettent rien. L'entrée du changelog est écrite par une
personne, avec le travail, et son titre (`## <version> — <titre> (<date>)`)
devient le message du commit et de l'étiquette : l'histoire s'écrit une
fois. Les vérifications passent par un préfixe optionnel, `RELEASE_RUN`
(vide = ce shell, `.venv/bin/<outil>` s'il existe ; un portable qui n'a que
podman y met sa ligne `podman run …`) ; git reste sur l'hôte, avec les clés.
La commande s'arrête à l'étiquette poussée : celui qui l'épingle le fait dans
sa propre configuration.

**Le rôle `engine` prend un `regie_source`** : une copie de travail du
produit sur le contrôleur. Posé, le rôle l'empaquette
(`files/source-archive.sh` : ce dont une roue se construit, la version
marquée `+local.<empreinte de l'arbre>`, reproductible), copie le fichier sur
l'hôte et y installe le moteur — un changement du moteur atteint un cerveau
sans étiquette, et `regie --version` le dit. L'installation est clée sur
`local:<empreinte>` : une édition est une nouvelle installation, une copie
inchangée ne change rien, et la convergence suivante sans `regie_source`
voit une référence qui n'est pas l'étiquette, remet l'étiquette et retire
l'archive. Vide, c'est l'étiquette — le seul chemin qu'une flotte prend.
Avant, la surcouche d'une flotte ne portait que la collection : 0.28.1 et
0.28.3 ont été coupées pour essayer une ligne du moteur. Lu à la première
convergence par la surcouche : la ressource de l'Atelier porte la version du
moteur dans son `?v=`, donc une surcouche la repointe une fois et
l'épinglage la remet (`apply: 1 changed` dans chaque sens) — c'est ce que
`?v=` est pour.

## 0.28.3 — un script refait passe par unavailable (2026-09-06)

L'aller-retour de preuve de V1 (l'étiquette d'une ambiance changée puis
remise, deux convergences sans redémarrage) a montré la dérive du QG arrêtée
par le rechargement de son script et jamais reprise : le démarreur de 0.28.1
attendait un script « né de rien » (`not_from` tous les états réels), et le
registre garde l'entité — un script refait par un rechargement passe par
`off` → `unavailable` → `off`, lu sur le websocket pendant la convergence, et
l'automatisation refaite par `on` → `unavailable` → `on`. Le déclencheur est
`from: unavailable, to: off` (5 s) : exactement la renaissance, jamais la fin
naturelle `on` → `off`. La dérive du Passage, dont le script n'a pas bougé, a
traversé les quatre rechargements sans s'arrêter.

## 0.28.2 — le grain est le domaine dont le bloc a bougé (2026-09-06)

Lu dans les traces de la convergence de 0.28.1 : une automatisation retouchée
dans six paquets de pièces, et `up` a rechargé les cinq domaines de chaque
fichier — le rechargement des `template` a refait les capteurs (`_default`,
`house_palette`, les occupations), et toute automatisation qui les regarde a
tiré (un état né de rien passe `not_from: unavailable`) : la palette a
repeint deux fois les pièces allumées et relancé leurs marches. Une demande
porte désormais l'empreinte du bloc qu'elle couvre — le domaine seul, sous sa
forme normale, une référence `!secret` déplacée comptant — et n'est faite que
si l'empreinte a bougé : une ambiance retouchée recharge les scripts, pas les
capteurs à côté ; un commentaire déplacé ne demande rien (« nothing to do »).
La mémoire de 0.28.0 (des listes sans empreintes) est lue une fois comme
« tout a bougé ». Trouvé à côté, à écrire dans la maison : un capteur refait
par un rechargement est une naissance que `not_from` ne filtre pas — le
déclencheur des paquets `signals`, `palette` et `when` a besoin d'une garde
`trigger.from_state is not none` le jour où un bloc `template` change pour
de vrai.

## 0.28.1 — une marche qui finit d'elle-même ne se relance pas (2026-09-06)

Lu en direct trois minutes après la convergence de 0.28.0 : les démarreurs du
Passage et du QG se déclenchaient toutes les cinq secondes. La palette du jour
n'a pas de vie aujourd'hui — le script `_life` vérifie `pal.life` et finit
aussitôt — et le déclencheur « revient `off` 5 s » de 0.28.0 prenait cette
fin naturelle (`on` → `off`) pour un script refait. Le déclencheur ne compte
plus que l'entité REFAITE, dont l'état ne vient de nulle part (`not_from`
tous les états réels — un rechargement retire et recrée un script dont le
texte a changé ; au démarrage, l'événement de départ passe le premier grâce
aux 5 s) ; une marche qui s'arrête d'elle-même n'est jamais un déclencheur.
Pas de rendu de la maison sans un `_life` ou un `_drift` : le paquet de chaque
pièce à marche change, la convergence recharge (automation puis script) et ne
redémarre pas.

## 0.28.0 — recharger, pas redémarrer (2026-09-06)

Le pas V1 de l'audit (H50 ; Tom : « ok go with your recos ») : `up`
redémarrait le cerveau pour tout fichier changé sous `home-assistant/` — 77
redémarrages en sept jours, une ambiance retouchée = la maison sans cerveau
une minute. Home Assistant relit en direct ce que les paquets portent : `up`
demande désormais, par domaine, ce que le fichier changé tient (les aides
`input_*`, `counter`, `timer`, `schedule`, `template`, `group` — les groupes de
rôle sont `light: platform: group` —, `scene`, `automation`, `script`, et
`homeassistant.reload_core_config` pour un `customize:`), les thèmes par
`frontend.reload_themes`, une page YAML par l'événement `lovelace_updated` (le
fichier est relu à la prochaine demande, les pages ouvertes redemandent), rien
pour un fichier de `www/`. Un redémarrage reste la réponse à ce qui n'est lu
qu'au démarrage : `configuration.yaml`, `secrets.yaml`, un composant, l'unité
— et à un mot d'un paquet que la table ne connaît pas. Les demandes de chaque
fichier sont mémorisées (`.regie/reloads.json`) : un paquet retiré fait
recharger une dernière fois les domaines qu'il tenait — jusqu'ici un fichier
disparu ne redémarrait même pas. `up` parle avec le jeton du chef d'orchestre ;
sans jeton (une première convergence) ou jeton refusé, il redémarre et le dit ;
un rechargement refusé (une configuration invalide) est une faute, pas un
redémarrage. Les automatisations avant les scripts ; Home Assistant garde en
marche ce dont le texte n'a pas bougé.

Deux cavaliers. **Le gabarit de l'unité gagne `StopTimeout=60`** : chaque
arrêt par `up` tuait le cerveau au bout des 10 s de podman (24 sessions
d'enregistreur inachevées en sept jours) ; sous les 90 s de systemd. podman
fige la valeur à la création du conteneur : elle vaut à partir du redémarrage
qui SUIT celui qui la pose. **Le démarreur d'une marche relit ses scripts** :
un rechargement arrête une marche dont le script a changé et aucun événement
de démarrage ne suit — chaque script de marche qui revient `off` (5 s) sous un
interrupteur encore allumé est un déclencheur de plus, un script déjà en marche
n'est pas touché ; la vie (`_life`) est relancée comme la dérive.

## 0.27.0 — le régime de l'enregistreur (2026-09-06)

L'audit de la maison (Tom : « fully audit our HA infra to determine what is
good to change »), lu en direct sur le cerveau : 280 618 des 333 799
événements d'une semaine sont des `call_service` — chaque pas d'une marche en
émet un — et rien ne les relit : le journal et l'historique sont construits
sur les états, la trace d'un script vit dans son propre magasin. Le gabarit de
base exclut désormais ce type d'événement de l'enregistreur
(`recorder: exclude: event_types: [call_service]`) ; `recorder` n'est pas un
membre de `default_config` (c'est `history` qui l'amène), le bloc est donc
unique, avec ou sans `my` — les tests le gardent. Lu avant de changer, pour ne
pas promettre plus que la ligne : les tables d'événements pèsent 86 Mio des
463 de la base ; les 369 autres sont la table des états et ses index —
470 095 lignes de lumières sur les 580 409 d'une journée, les groupes et les
ampoules qu'une marche repeint — l'affaire de la marche, pas de l'enregistreur.

## 0.26.2 — une ambiance retirée n'a plus de fantôme (2026-09-05)

Tom : « let's fix the ghost script prune in the product ». L'écart connu
depuis les quatre ambiances retirées du Passage : la ligne d'un script YAML
dans le registre est son identifiant d'objet (`corridor_cinema`), jamais un
`unique_id` `regie_`, et la règle des orphelins ne le voyait pas — le script
restait `unavailable · restored: true` à travers les convergences et les
redémarrages (le script de la pastille à 0.26.0, pareil). Le rendu s'en
souvient désormais : le manifeste porte `scripts` (les identifiants de tous
les scripts des paquets rendus) et `scripts_gone` (tout ce que la maison a
rendu un jour et ne rend plus, gardé jusqu'au retour de l'ambiance) ; le chef
d'orchestre retire du registre un script de cette liste qui lit `unavailable`.
Un script d'une personne, ou un des nôtres encore rendu, n'est pas touché.
Un cerveau qui a connu un fantôme avant ce numéro ne le voit pas dans sa
mémoire : à retirer une fois à la main, comme avant.

## 0.26.1 — un fantôme est ce que rien ne rend plus (2026-09-05)

Lu à la convergence de 0.26.0 : « orphan: light.office_night removed (nothing
renders it now) » — et le paquet `lighting_office.yaml` le rend toujours. La
règle des fantômes (0.17) retirait toute entité à `unique_id` `regie_` qui lit
`unavailable` ; un groupe de rôle dont la seule ampoule est débranchée (la
veilleuse de L'Atelier, le projecteur à l'essai) lit `unavailable` aussi, et
ses mains visaient le vide (`light.unassigned_lights` de même). Le chef
d'orchestre lit désormais les `unique_id` des paquets rendus et ne retire que
ce qu'aucun paquet ne nomme plus ET qui lit `unavailable`. `group.reload` a
rendu les deux groupes au cerveau.

## 0.26.0 — « Palette du jour » est un état (2026-09-05)

Tom : « palette du jour is a state but should not light up the entire house,
it should simply set the state but the lights up and down stays manual or via
automations ». La pastille de la carte de la maison allumait chaque pièce
(`look: today, rooms: all`). Elle devient un interrupteur :
`input_boolean.house_palette` « Palette du jour », né éteint. Tant qu'il est
allumé, « allumer » veut dire la palette dans chaque pièce qui a sa part : le
capteur `sensor.<pièce>_default` (ce que « on » veut dire maintenant) répond
`today` — la lumière au mouvement, le on d'une télécommande, le retour du
courant, tout ce qui allume une pièce le lit déjà. À la bascule, une pièce
ALLUMÉE dans une de ses ambiances par défaut prend ce que « on » veut dire
maintenant (la palette quand l'interrupteur s'allume, l'ambiance de l'heure
quand il s'éteint) ; une pièce dans une ambiance nommée (Cinéma, Omega) n'est
pas touchée ; rien n'est allumé ni éteint (la clause de H32). Le script
`script.house_palette_today` n'existe plus — il reste un fantôme sur un
cerveau qui l'a connu, à retirer à la main (l'écart connu des scripts
retirés). « Repeint les pièces » ne change pas : un changement de palette
repeint les pièces allumées dans une ambiance à palette.

## 0.25.6 — une release qui pointe sur elle-même (2026-09-05)

`v0.25.5` embarque `regie_version: v0.25.4` dans le rôle engine (et galaxy.yml
en 0.25.4) : la flotte a reconstruit la boîte à outils, convergé `changed=0`,
et le cerveau servait encore la ressource en 0.25.4 — le défaut de 0.12.1,
revenu par la même porte. 0.25.6 est le même code avec les trois numéros
alignés, et un test (`tests/test_release.py`) refuse désormais un paquet, une
collection et un rôle qui ne disent pas la même chose. `v0.25.5` reste
publié, pas à épingler.

## 0.25.5 — une main qui éteint met fin à la marche (2026-09-05)

Tom, sur toutes les ambiances vivantes : « the flow make them comes up when
put off ». Une ampoule éteinte à la main (télécommande, appli, interrupteur)
était rallumée au pas suivant de la dérive — `light.turn_on` sur une ampoule
éteinte l'allume. Désormais la marche ne peint qu'une ampoule ALLUMÉE : chaque
pas est sous un `if` sur l'état de l'ampoule (plus sa garde `room.alive[k]`
pour les candidates), et quand toutes les ampoules de l'ambiance sont
éteintes, le premier pas coupe l'interrupteur ↻ et arrête le script — une
main a fini la marche. La vie fait de même : un signe ne tombe que sur une
ampoule allumée (le vivier est filtré par `is_state`), un vivier vide ne
lance pas de fx, et toutes éteintes = la boucle finit avec son interrupteur.

Ce que ça change dans la journée : on éteint une ampoule (ou la pièce) et
elle reste éteinte ; on la rallume à la main et, si la dérive court encore,
elle reprend sa couleur au pas suivant.

## 0.25.4 — le quart évité peut passer par zéro (2026-09-05)

Tom, sur l'anneau du jour : « still impossible to have 300 - 180 » — c'était
le quart ÉVITÉ, écrit `[de, à]` avec de < à, qui ne pouvait pas passer par
0°. Il le peut : l'arc libre est la distance horaire de « à » vers « de »
(`free_arc`), le tirage, le gabarit du capteur, `check` et les poignées de
l'anneau le lisent ainsi ; un arc tiré peut finir là où l'évité commence (les
bouts sont du côté libre). Avec `avoid: [45, 105]` rien ne change.

`v0.25.3` porte ce code sans son numéro de version (une chaîne de release
qui n'a pas attendu son script) : publié, pas à épingler — 0.25.4 est le même
code avec le numéro, donc l'URL de la ressource qui fait recharger la carte.

## 0.25.2 — l'arc d'une palette gardée fait le tour (2026-09-05)

Tom, sur l'anneau : « from 300 to 180 for example, but the selector being
stopped at 0 it is impossible ». L'aide `width` d'une case plafonnait à 220°,
la plus large harmonie que le jour puisse tirer — au-delà le cerveau refusait
la valeur et la poignée semblait bloquée. Une palette faite à la main est
aussi large qu'on veut : la largeur va de 5 à 360°, l'anneau suit.

## 0.25.1 — la fenêtre se dessine une fois (2026-09-05)

Tom, sur le téléphone : « sliders and scroll on phone and many buttons seems
not working as if a state is reloading everytime ». C'était exactement ça :
Home Assistant tend à chaque carte un nouvel objet `hass` à chaque état qui
bouge dans la maison, et la carte redessinait toute la fenêtre à chaque fois —
une pression perdue entre le doigt posé et le doigt levé, le défilement remis
à zéro, un curseur arraché.

- **La fenêtre se dessine une fois** (la coquille, l'overlay qui garde son
  défilement) et ne se rafraîchit que quand ce qu'elle MONTRE a changé (une
  signature des aides de l'onglet et des noms gardés), jamais sous un doigt
  (un glisser, un curseur, un champ en cours de frappe). La ligne de la carte
  est retouchée, pas reconstruite.
- **« Enregistrer sous… » demande le nom en ligne** (un champ et OK) : la
  webview de l'application compagnon peut avaler `prompt()`. Un « Supprimer »
  ou une nouvelle palette ramène l'onglet qu'il faut. La version dans l'URL de
  la ressource fait recharger le fichier au téléphone.

## 0.25.0 — L'Atelier des palettes, le pas 2 : la fenêtre (2026-09-05)

Tom : « go for le réglage button cause here it is kind of really annoying with
this interface ». La fenêtre remplace les lignes.

- **`regie-atelier.js`, la carte du produit** (`base/www`, copiée avec le pack
  `palette`, enregistrée par apply comme ressource Lovelace à côté de celle du
  plan — `resource atelier`, la version dans l'URL) : sur les Réglages une
  ligne (le nom de la palette en force, un échantillon de son arc, « Ouvrir »)
  ; le bouton ouvre la fenêtre par-dessus la page. Les onglets sont les
  palettes par nom : « Du jour · les règles », celles du fichier (en lecture,
  « Dupliquer » en fait une copie éditable), celles gardées, « + Nouvelle ».
  Une palette gardée s'édite en place : le nom, **l'anneau** (les deux poignées
  de l'arc, le point d'accent, le quart évité en gris — tirés au doigt), la
  saturation, l'éparpillement, le blanc, **la courbe** (quatre points sur les
  périodes, tirés), les vives (un nombre ou « toutes »), **les puces** des
  formes que fx.yml active, la cadence, puis « Essayer », « Au hasard »,
  « Enregistrer sous… », « Supprimer » (confirmé d'une seconde pression). Les
  règles du jour : les poids, les deux poignées du quart évité sur l'anneau,
  les plages, la courbe, les formes, la cadence, la part des jours, et **la
  semaine** tirée avec ces règles (l'arithmétique du produit portée en JS,
  les sept tirages dans l'ordre, le sel de la maison). Tout passe par les
  aides du cerveau (`hass.callService`) — le capteur, le repeint et `--pull`
  n'ont rien à apprendre ; un curseur n'envoie que sa dernière valeur (120 ms).
- La carte ne parle à personne d'autre que Home Assistant, n'ouvre ni fetch ni
  socket, se définit sous `regie-palette-atelier` et se déclare dans
  `window.customCards`. Les lignes des cases et des règles quittent les
  Réglages ; les quatre lignes de base restent. 323 tests.

## 0.24.0 — L'Atelier des palettes, le pas 1 : les mains (2026-09-05)

La page « L'Atelier des palettes » (Tom : une fenêtre, pas un onglet ; des noms
libres, pas « Perso 1 » ; un bouton « Au hasard » ; l'accent, une couleur comme
les autres ; les parts des pièces restent au fichier). Ce pas pose LES MAINS :
tout se règle déjà sur le téléphone, en lignes ; la fenêtre vient au pas 2.

- **Les palettes gardées sous un nom libre** : `controls.palette: { keep: N }`
  (huit par défaut) déclare N cases (`house_palette_k<n>_*`) — chaque part
  d'une palette en aides : l'arc (début, largeur), l'accent, la saturation,
  le blanc, la courbe de niveau par période, l'éparpillement, les vives (un
  nombre ou « toutes »), les formes de vie (un texte « glitch, lightning »),
  leur cadence. **Le nom est la façade** : le sélecteur « La palette » liste
  le jour, les palettes du fichier et chaque nom gardé — une automation le
  tient à jour à chaque nom qui bouge (`input_select.set_options`) et garde la
  palette choisie sous son nouveau nom quand on la renomme ; le capteur
  résout un nom vers sa case. « Nouvelle » copie la palette en cours dans la
  première case libre ; « Au hasard » retire une case au sort dans les règles
  du jour (la graine vient de l'horloge : le bac à sable refuse une plage
  au-delà de 100 000, lu en direct) ; « Supprimer » vide le nom. Sur les
  Réglages, une case n'affiche ses lignes que tant qu'elle porte un nom.
- **Les règles du jour en aides** (`house_palette_today_*` : les poids des
  harmonies, l'arc évité, les plages de saturation, d'éparpillement, de
  vives, la courbe, les formes et la cadence de vie, la part des jours) : le
  capteur lit LES AIDES pour tirer le jour, `regie palette --root` les relit
  pour comparer. **Semées du fichier et le suivant** : le chef d'orchestre se
  souvient de ce qu'il a semé ; une règle que le téléphone n'a pas touchée
  prend la nouvelle valeur du fichier (`le fichier a bougé, l'UI non`), une
  règle éditée sur le téléphone est gardée, une règle bougée des deux côtés
  est dite `hand` (`regie palette --pull` garde celle du cerveau, ou l'on édite
  le fichier). Prouvé en direct sur trois poids.
- **`regie palette --pull [--fx]`** réécrit le bloc `palettes:` du fichier —
  les palettes nommées du fichier telles quelles, les cases gardées ajoutées
  par leur slug, les règles du jour telles que le cerveau les tient ; chaque
  autre octet du fichier est gardé. `scripts/palette-pull` côté flotte
  (comme `plan-pull`). Une case dont le fichier porte le nom est libérée à la
  convergence. `--keep` disparaît.
- **L'accent est une couleur de la marche** : une ampoule vagabonde s'attarde
  sur l'accent un cinquième de son cycle (`ACCENT_DWELL`), chacune sur son
  horloge — à tout instant aucune, une, deux, quatre le portent, et on y
  glisse en rampe. `color: accent` quitte la grammaire (dit clairement) : la
  lampe qui se détachait est une candidate sur l'arc. Prouvé sur hall_4 :
  l'arc du jour parcouru, puis 212° tenu vingt secondes, deux fois en 150 s.
- La maison témoin : quatre cases, Soirée suit la palette pour son blanc.
  322 tests.

## 0.23.0 — La Palette du jour, le pas 4 : la maison (2026-09-04)

La maison applique la palette avec les verbes qui existent, et la famille la
fait sur le téléphone.

- **La pastille « Palette du jour »** sur la carte de la maison :
  `script.house_palette_today` — `look: today, rooms: all`, chaque pièce qui
  déclare sa part la prend (une seule pression, tout le plat).
- **« Repeint les pièces »** (`input_boolean.house_palette_repaint`, né allumé
  — Tom : « it repaints what is on but never puts things on ») : quand le
  capteur change — l'heure, le tirage, le sélecteur —, chaque pièce ALLUMÉE
  dans une ambiance qui lit la palette la reprend ; une pièce éteinte reste
  éteinte, une pièce dans une autre ambiance n'est pas touchée. Lu en direct :
  un `not_from` sur un attribut-dictionnaire fait lever l'écouteur à chaque
  changement, et le repeint ne courait jamais — retiré.
- **L'Atelier** (`controls.palette: true`, ou `{ slots: N }`) : quatre
  curseurs (début et largeur de l'arc, accent, saturation), trois sélecteurs
  (blanc, vives, vie « comme <palette nommée> »), un nom ; « Essayer » met le
  sélecteur sur l'Atelier (le repeint fait le reste) ; « Ajouter » garde les
  nombres dans la première case Perso libre sous le nom tapé, et le sélecteur
  la prend — trois cases par défaut, le capteur les lit comme une palette
  nommée, l'étiquette est le nom tapé.
- **`regie palette --keep --root`** imprime les cases remplies en bloc
  `palettes:` pour fx.yml (l'id = le nom en slug) ; **le chef d'orchestre
  libère une case dont le fichier porte le nom** à la convergence suivante —
  le fichier est le dessin, le téléphone le brouillon.
- **La vie (0.22.3 dans ce pas)** : l'interrupteur ↻ est relu APRÈS l'attente
  — un signe ne tombe plus jusqu'à trois minutes après qu'une main l'a coupé
  (lu en direct : un éclair à 20:02:39 sur un interrupteur coupé à 20:01) ; le
  bassin des immobiles grandit sur un namespace (la portée d'un `set` dans une
  boucle, encore). 319 tests ; la suite en 4 minutes (un seul rendu de la
  maison témoin par passage, les balayages Jinja échantillonnés).

## 0.22.2 — une ambiance « today » a de la vie dès qu'UNE palette en a (2026-09-04)

Lu en direct à la preuve du pas 3 : Omega choisie dans le sélecteur, l'ambiance
« Palette du jour » du Passage tirée, et `script.corridor_today_life` absent —
les règles du jour n'ont pas de vie (le défaut de la maison) et `life_plan` ne
regardait qu'elles. Une ambiance `palette: today` SUIT LE SÉLECTEUR : sa boucle
existe pour toutes les formes que le jour OU une palette nommée peuvent porter,
et le capteur dit à chaque départ lesquelles, à quel rythme, ou rien.

## 0.22.1 — deux tests rouges passés sous un tuyau, et les plans mis en cache (2026-09-04)

`v0.22.0` a été étiqueté avec deux tests rouges : la chaîne de release lisait
`pytest | tail` et le tuyau cachait le code de sortie (0.16.3 avait vu le même
piège dans la CI). Le produit ne change pas ; 0.22.0 reste publié et n'est pas
à épingler.

- Les deux attentes : Soirée de la maison témoin suit la palette (0.21) donc sa
  luminosité est un gabarit, pas un nombre ; et l'arrêt des dérives par toute
  autre ambiance nomme aussi le script de vie.
- **Les plans sont mémorisés par (pièce, ambiance)** — `scene_palette`,
  `drift_plan`, `life_plan`, et les formes chargées une fois par maison : le
  gabarit des scènes les demande des dizaines de fois par rendu, et la vie
  relisait toute la bibliothèque des formes sur le disque à chaque appel (la
  suite entière passée de 3 à 8 minutes, puis au-delà des 10).

## 0.22.0 — La Palette du jour, le pas 3 : la vie (2026-09-04)

Une palette peut porter des SIGNES DE VIE — `life: { shapes, every, chance }` —
et une ambiance qui la lit les montre : un effet au hasard sur une ampoule au
hasard, à quelques minutes d'intervalle, tant que l'ambiance tient.

- **Le script `<pièce>_<ambiance>_life`** à côté de la dérive, derrière le même
  interrupteur ↻ (H36 : ce qui bouge s'arrête d'un doigt) : `variables` (la
  palette, les tirages de la pièce), une condition — pour `today`, le capteur
  dit si le jour a de la vie (`pal.life`, rien les jours sans) —, puis la
  boucle tant que l'interrupteur est on : une attente tirée dans `every`, un
  tirage (une forme parmi celles de la palette, une ampoule dans le bassin que
  L'ENVELOPPE permet), `script.fx_<forme>` sur elle avec son instantané et sa
  remise, et jamais la même ampoule deux fois de suite (`last`).
- **L'enveloppe choisit l'ampoule** : une forme de NIVEAU seul (glitch, flicker,
  thump…) peut tomber sur n'importe quelle ampoule, une vagabonde comprise — un
  flash de niveau se pose sur la couleur et le pas suivant de la dérive repeint
  ; une forme de COULEUR (lightning, ember, neon — `moves_colour` lit les pas,
  briques comprises : un `colour` non nul ou un `ct`) ne tombe que sur une
  ampoule IMMOBILE — jamais une `roam`, une candidate seulement un jour qui l'a
  laissée immobile (`room.alive`). `check` refuse une forme de couleur sans
  ampoule immobile où se poser.
- **Une pièce refuse d'un mot** : `life: false` sur l'ambiance (La Piaule, les
  Douches, Doux) — rien ne clignote là quoi que dise la palette ; `check`
  indique un `life:` sur une ambiance sans palette. La maison témoin : `nuit_bleue`
  a de la vie (glitch + lightning), Soirée suit la palette pour sa lampe et
  refuse la vie ; 315 tests.

## 0.21.0 — La Palette du jour, le pas 2 : la pièce dit sa part (2026-09-04)

Une ambiance LIT la palette : `palette: today` (ou une palette nommée) sur
n'importe quelle ambiance, et ses nombres deviennent des gabarits lus au
rappel — le même script peint lundi et mardi autrement sans se re-rendre.

- **Quatre mots sur les clés qui existent** (Tom : « use the words that will
  standardize ») : `color: band` étale les places le long de l'arc dans
  l'ordre du layout (un préfixe se déplie place par place, chacune sa teinte)
  et en fait des CANDIDATES ; `color: roam` marche toujours ; `color: accent`
  = la lampe seule (l'accent, sinon le bout de l'arc) ; `ct: white` = le blanc
  de la palette. Un hex ou un mot de ct reste tel quel. **Chaque `brightness:`
  d'une ambiance à palette** passe par la courbe de niveau (la période de la
  maison, `sensor.house_period`) et par l'éparpillement du jour de l'ampoule,
  borné 1–100.
- **Les tirages de la pièce** (`room_draw` / `room_jinja`, une arithmétique,
  un test qui les compare sur 400 jours × 5 règles) : depuis le jour et le
  tirage du capteur, le sel et l'id de la pièce — COMBIEN de candidates
  marchent (`alive` : un nombre, `all`, une plage) et à partir d'où (le choix
  tourne avec le jour), puis un éparpillement par ampoule (± jitter). Une
  liste posée dans une boucle Jinja est locale à la boucle : les listes vivent
  sur le namespace (lu au premier rendu : `alive: []`).
- **Le script de l'ambiance** ouvre par un pas `variables` (`pal` = le
  capteur ou les nombres de la palette nommée, `period`, `room` = les tirages)
  puis les `light.turn_on` en gabarits ; **la dérive** d'une ambiance à
  palette est implicite (les `roam` toujours, les candidates derrière une
  garde `room.alive[k]`), les bouts de l'arc lus sur le capteur à chaque pas
  (`hue_template` prend des expressions : `(lo + width * t) % 360`), la
  saturation aussi ; `run: drift: { period, step }` peut encore régler l'allure.
- **`check`** refuse un mot de palette sans `palette:`, une palette que le
  fichier ne nomme pas, une ambiance à palette sans le pack ; il indique une
  ambiance à palette sans aucun de ses mots (seule la courbe s'applique) et
  deux `accent` dans une pièce. Le schéma apprend les mots et la clé.
- La maison témoin : Le Salon gagne « Palette du jour » (le devant en `band`,
  le centre arrière en `accent`, la lampe en `white`). 311 tests.

## 0.20.1 — « Une autre » compte dès la première pression (2026-09-04)

Lu en direct au premier pas de la palette : le bouton pressé, le compteur
resté à 0, l'automation `on` et jamais déclenchée. Un `input_button` naît
`unknown` et sa PREMIÈRE pression part de là — le `not_from: [unavailable,
unknown]` hérité de 0.18.1 (un déclencheur `to:` part aussi d'`unavailable`
au redémarrage) l'avalait. Seul `unavailable` n'est pas une pression ; le
test du pack le fixe. Aucun autre code ne change.

## 0.20.0 — La Palette du jour, le pas 1 : la valeur (2026-09-04)

La page « La Palette du jour » (le design, six corrections et six réponses de
Tom) : une palette pour toute la maison, tirée chaque jour sans tête de clown.
Ce pas pose LA VALEUR ; les pièces, la vie et l'atelier viennent aux pas suivants.

- **`palette.py`** : une palette est une valeur en quatre parts, chacune
  facultative — les couleurs (UN arc du cercle chromatique parcouru dans le
  sens croissant et qui ne traverse jamais le quart jaune-vert `avoid:
  [45, 105]`, UN accent pris de l'autre côté — rouge à ambre pour un arc
  froid, cyan à bleu pour un arc chaud —, une saturation, un mot de blanc :
  neutre quand le milieu de l'arc est froid, chaud sinon), le niveau (une
  courbe sur les périodes de la maison + un `jitter`), les vives (`alive`),
  la vie (`life`, des effets de temps en temps). Une palette NOMMÉE donne des
  nombres ; `today` donne des RÈGLES (harmonies pondérées `degrade` 100–150°
  · `duo` 30–50° · `uni` 15–25° · `libre` 150–220° à poids 0, l'arc évité,
  les plages) et le jour TIRE dedans — une fonction pure de (jour, tirage,
  sel) comme la teinte de la dérive l'est de l'horloge : rien de stocké, un
  redémarrage ne change rien, Noël s'imprime d'avance. Le générateur
  minimal-standard (Park–Miller, x ← 16807·x mod 2³¹−1) tourne DEUX fois
  depuis une seule arithmétique : ici, et dans le gabarit du capteur
  (`jinja_body`) — un test prouve qu'ils s'accordent sur dix ans de jours.
  Le sel est le nom de la maison ; le jour tourne à l'heure de `turns`
  (06:30), dans le fuseau de la MAISON.
- **Pack `palette`** : `sensor.house_palette` (l'état = la source `today` ou
  le nom ; les attributs `label` et `palette`, ce dernier un dictionnaire
  `lo · hi · width · accent · saturation · white · white_kelvin · curve ·
  jitter · alive · life · day · roll`), `input_select.house_palette` (Du jour
  · les nommées), `input_datetime.house_palette_turns` (« Change à »),
  `counter.house_palette_roll` derrière `input_button.house_palette_another`
  (« Une autre » : un tirage de plus pour la journée) ; les deux boutons
  semés UNE fois par le chef d'orchestre (les knobs), la famille les possède
  ensuite. `controls.palette: true` met une ligne sur la carte de la maison
  et les trois lignes sur les Réglages.
- **`fx.palettes:`** dans le schéma (à côté de `kelvin:`) ; `check` refuse
  une harmonie inconnue, des poids nuls, un arc évité qui ne laisse pas la
  plus large harmonie, un `jitter` au-dessus de 30, une forme de `life`
  inconnue ou pas activée, un `every` sous 60 s, une `turns` qui n'est pas
  une heure, une courbe sur une période inconnue ; il indique un arc nommé
  qui traverse le quart évité (un choix de la main, dit), `libre` plus lourd
  que les autres, les palettes écrites sans le pack, le pack sans
  `controls.palette`.
- **`regie palette <home> [--next N] [--day] [--roll] [--name] [--plain]
  [--root]`** : les jours à venir tels que la maison les tirera, en barres
  de couleur dans le terminal ; avec `--root`, ce que le cerveau dit
  aujourd'hui et s'ils s'ACCORDENT.
- La maison témoin porte une palette nommée (`nuit_bleue`) et les règles du
  jour. 301 tests.

## 0.19.2 — une ambiance arrête la dérive en vol, les flèches parcourent les ambiances nommées (2026-09-04)

Lu en direct, la flèche → pressée onze fois en trente secondes : la pièce a
parcouru toutes les ambiances du fichier, `alarm` comprise, et Kowloon a
peint ses teintes par-dessus Salle d'arcade — « certaines lumières ne
suivent pas ».

- **Pack scenes** : une ambiance coupe l'interrupteur d'une dérive ET arrête
  son script (`script.turn_off`) — une itération en vol repeignait ses
  marcheurs par-dessus l'ambiance suivante.
- **Pack hands** : les flèches parcourent les ambiances que la ligne de la
  télécommande nomme (`looks: [...]`, dans l'ordre), sinon celles du fichier
  sans `alarm` (un état de la maison, pas une promenade) ; `check` refuse une
  ambiance nommée que la pièce n'a pas.
- **Pack when** : le déclencheur compagnon d'une `source:` (la chose qui se
  rallume en la lisant encore) ne part que de `off`/`standby` — un lecteur
  passe de `playing` à `on` pour une pause, ce n'est pas une main qui allume
  le téléviseur.

## 0.19.1 — un STYRBAR se lie d'UNE seule attache, et rejoint par le coordinateur (2026-09-04)

Lu en direct l'après-midi, aucune télécommande ne parlait plus depuis
l'installation de la veille — trois causes, toutes dans la page du STYRBAR
et dans ses trames :

- **Un STYRBAR qui rejoint par un routeur garde ses boutons pour lui** (sa
  page : « *it's important to pair this device through the coordinator* »).
  La fenêtre d'appairage de `regie pair` s'ouvre sur le coordinateur SEUL
  désormais (`permit_join` avec `device: Coordinator`) ; `--anywhere` ouvre
  la porte de chaque routeur, pour une chose que la radio du coordinateur
  n'atteint pas.
- **Une remise à zéro efface la table d'attaches de la télécommande, et
  Zigbee2MQTT ne refait pas sa configuration à un rejoin qu'il connaît** :
  `bridge/request/device/configure` (nommé ainsi, `configure` seul ne fait
  rien) pendant que la télécommande est pressée — documenté ; le chef
  d'orchestre ne le fait pas encore (13.34 g bis).
- **La forme de l'attache d'un STYRBAR 2.4 à une pièce** (profil `styrbar`,
  `binding:`) : UNE attache, `genBasic` → le groupe, porte toutes ses
  commandes ; les attaches par cluster que le convertisseur pose sur le
  coordinateur (`genOnOff · genLevelCtrl · genScenes`) passent devant et
  affament le groupe — elles sont retirées, du coordinateur comme du groupe
  ; le coordinateur rejoint le groupe pour continuer d'entendre (les trames
  arrivent avec l'id du groupe), et n'en est jamais retiré. Prouvé cerveau
  éteint : off, on, plus fort — et le cerveau entend chaque geste. Une
  télécommande non liée garde les attaches du convertisseur.

## 0.19.0 — les mains (2026-09-04)

Le pas 3 de la grammaire (« One Grammar, Written Once ») : les télécommandes.
Quatre couches, un rôle chacune — l'appareil dit (du brut, par transport) ; un
PROFIL de gestes par modèle le traduit dans les mots de la maison ; un
COMPORTEMENT sur l'étagère du produit lie les mots aux verbes, avec des champs
que la maison remplit (comme une forme d'fx) ; un verbe se rend une fois. La
maison écrit une ligne par télécommande.

- **Trois profils** (`hands.py`), lus sur les appareils du cerveau : le STYRBAR
  (Zigbee2MQTT — entendu sur `<base_topic>/<chose>/action`, la valeur nue
  republiée à chaque geste ; `on · off · hold_on · hold_off · left · right ·
  hold_left · hold_right`, chaque relâchement = `release`), la molette BILRESA
  (Matter — neuf `event.<chose>_<endpoint>` ; par canal n : 3n−2 monte, 3n−1
  descend, 3n clique ; un tour de K crans = un seul `multi_press_K` ; `turn ·
  click · double · triple · hold`), le double bouton BILRESA (`top · bottom`,
  `_double`, `_hold`). Un événement Matter ne compte que si son heure change
  (ni un redémarrage, ni un retour d'unavailable).
- **Quatre comportements** sur l'étagère (`packs/hands/behaviours/`) :
  `room_remote`, `house_remote` (champs `welcome`, `open_plan`),
  `dimmer_wheel` (un canal prend le profil de sa cible — une lumière ou un
  lecteur), `bath_button` (champs `full`, `dim`). Une télécommande LIÉE
  (`bind:`) garde ses gestes du maillage sans `level` du cerveau : le cerveau
  complète on/off avec l'ambiance de l'heure, ne double jamais.
- **Sept verbes de plus** (`verbs.py`) : `toggle` (l'ambiance si la pièce est
  éteinte, sinon off), `level` (`up`/`down` tenus — une boucle que le geste
  suivant arrête —, `step` = les crans d'un tour), `walk` (`whites` du chaud au
  froid et retour, `colours` autour de la roue ; un pas toutes les 2 s sur
  Zigbee, jamais de niveau avec), `pin` (les capteurs en retrait ; le geste
  suivant de la même télécommande le lève), `power: off` sur des `kinds:`,
  `volume: step`, `media` (play_pause · stop · next · prev), `say` (un indice
  jusqu'aux histoires) ; `look` prend `prev`/`next` (la mémoire de la pièce
  parcourt les ambiances du fichier) et une LISTE qui tourne ; `rooms: all` =
  chaque pièce qui a l'ambiance ; `then:` enchaîne un second verbe.
- **Pack `hands`** : `hands:` (propriété de pièce) — une clé par télécommande
  de la pièce, `behaviour:` et ce qui diffère ; UNE automation par télécommande
  (`regie_<pièce>_<télécommande>_hands`, mode restart : le geste suivant, le
  relâchement compris, termine une tenue) ; pas d'interrupteur — une
  télécommande est une main.
- **`check` refuse** : une clé qui n'est pas une télécommande de la pièce, un
  modèle sans profil, un comportement absent de l'étagère ou écrit pour un
  autre profil, un geste que le modèle n'a pas, un canal hors de 1–3 ou sans
  cible unique, une ambiance qu'une pièce n'a pas, `pin` sans capteur,
  `volume`/`media` sans lecteur, un mode/une histoire/une pièce inconnus, un
  champ vide, zéro ou deux verbes ; **indices** : `say`, un rôle que rien ne
  remplit (rend rien), une molette sans canal.
- La maison témoin : le STYRBAR du salon (lié), une molette au lit, un double
  bouton dans l'entrée.

## 0.18.2 — le tri des imports (2026-09-04)

Un bloc d'imports non trié dans le test du pack `when` (I001) — passé sous le
tuyau d'une chaîne qui avalait le code de sortie de `ruff check`. Aucun code du
produit ne change ; 0.18.1 reste publié, pas à épingler.

## 0.18.1 — une ligne entend une chose qui ÉTAIT quelque part (2026-09-04)

Lu en direct après 0.18.0 : la ligne `is: off` de la hotte avait couru à
l'heure du redémarrage de Home Assistant — un déclencheur `to:` part aussi de
`unavailable`, et la ligne `off` de l'ampli aurait rendu « l'ambiance d'avant »
à deux pièces à chaque convergence qui redémarre le cerveau. Les déclencheurs
du pack `when` portent `not_from: [unavailable, unknown]`. Aucun autre
changement.

## 0.18.0 — les choses choisissent l'ambiance (2026-09-04)

Le pas 2 de la grammaire (« One Grammar, Written Once ») : un bloc `when:`
dans le fichier de pièce — l'état d'une chose, ou le mode de la maison, choisit
une ambiance, un mode ou une histoire.

- **Les verbes, rendus une fois** (`verbs.py`) : `look` (un id d'ambiance,
  `default`, `before` — la mémoire de la pièce —, `off` ; sur une pièce ou
  plusieurs, `rooms:`), `mode`, `story`. Une ligne `when:`, une main (le pas 3)
  et une étape d'histoire parlent les mêmes ; aucune n'épelle une action.
- **Pack `when`** : `when:` (propriété de pièce, fragment du pack) — chaque
  ligne nomme une chose de la pièce et l'état qu'elle prend (`is:`) ou la source
  vers laquelle elle bascule (`source:`), ou le `mode:` de la maison ; et ce qui
  suit. UNE automation par chose qui parle (`regie_<pièce>_<chose>_when`, ses
  lignes en branches sur l'id du déclencheur), derrière un interrupteur
  `input_boolean.<pièce>_<chose>_when` sur les Réglages de la pièce (H36) ; le
  mode de la maison est un sujet comme un autre (`<pièce>_mode_when`). Une
  `source:` s'entend deux fois — l'attribut qui y passe, et la chose qui se
  rallume en la lisant encore (un ampli garde sa source à travers off) —, la
  branche vérifie la source dans les deux cas. `if: dark` demande d'abord le
  signal de la pièce (la règle de la lumière : une ligne `when:` n'est pas une
  main).
- **`check` refuse** : une chose d'une autre pièce ou sans entité ; ni `thing:`
  ni `mode:` ; `is:` et `source:` ensemble ou aucun ; zéro ou deux verbes ; une
  ambiance qu'une des pièces n'a pas ; une histoire ou un mode inconnu ; une
  pièce inconnue dans `rooms:` ; `mode` est un verbe sur la ligne d'une chose
  et le SUJET d'une ligne de maison (qui ne peut donc que `look` ou `story`).
- **Les interrupteurs naissent allumés** (comme ceux des capteurs, 0.17) : semés
  une fois par le chef d'orchestre, à la famille ensuite.
- La maison témoin : le téléviseur du salon prend le salon en cinéma et rend
  l'ambiance d'avant ; l'entrée s'allume à la maison quand il fait sombre.

## 0.17.0 — la pièce sent (2026-09-04)

Le premier pas de la grammaire des automatismes (la page « One Grammar,
Written Once », écrite ce matin sur le spec de Le Carton) : ce qui allume une
pièce sans une main demande d'abord si elle a besoin de lumière, et une main
ne demande jamais.

- **`binary_sensor.<pièce>_dark`** (pack signals), pour chaque pièce : la
  pièce a besoin de lumière — sa lecture de lux la plus HAUTE sous
  `dark_below:` (le fichier de pièce, en lux ; lue sur l'éclairement que ses
  capteurs de mouvement rapportent, `sensor.<capteur>_illuminance`), sinon,
  quand aucune lecture n'est un nombre ou que la pièce n'a pas de seuil, le
  soleil (`sensor.daylight` à `dark`). `check` avertit d'un `dark_below` dans
  une pièce sans capteur.
- **`binary_sensor.<pièce>_occupied` tient** : `delay_off` du `off_after` le
  plus long de ses capteurs — la seule vérité que lisent l'éclairage et le
  tableau.
- **L'éclairage au mouvement, réécrit** (pack lighting, comportement
  `motion_light`) : UNE automation par pièce sur son occupation, jamais une par
  capteur (`regie_<pièce>_motion`) ; l'ambiance de l'heure
  (`script.<pièce>_default`), jamais un `light.turn_on` qui rendait aux
  ampoules ce qu'elles tenaient la veille ; seulement si la pièce est sombre
  ET éteinte ; à l'extinction, seulement si ce sont les capteurs qui ont
  allumé (`input_boolean.<pièce>_lit_by_motion`, que chaque script d'ambiance
  efface — une pièce qu'une main a allumée est la pièce de la main). Trois
  aides : l'interrupteur de la famille (H36, `<pièce>_motion`, sur les
  Réglages de la pièce), la punaise (`<pièce>_pinned` : les capteurs en
  retrait, qu'un téléphone peut lever), la marque. Les options `lights:` et
  `only_at_night:` ne sont plus lues — `check` le dit.
- **La pièce se souvient de son ambiance** (pack scenes) :
  `input_select.<pièce>_look` et `_look_before`, écrits par chaque script
  d'ambiance (`off` d'abord — et entre guillemets : nu, YAML en fait un
  booléen —, une aide neuve lit off ; `before` ne bouge que si l'ambiance
  change). `script.<pièce>_default` appelle l'ambiance par son propre service
  et l'ATTEND : `script.turn_on` rendait la main aussitôt, et un appelant qui
  marque la pièce après lui courait contre les écritures de l'ambiance.
- **Le chef d'orchestre nomme toutes les entités de l'appareil d'une chose**
  sous son nom : `<domaine>.<id>_<quoi>` — un interrupteur Matter par son
  ENDPOINT (les neuf d'une molette, les deux d'un double bouton : le nombre
  qu'un profil de gestes parlera), le reste par son propre nom (illuminance,
  battery, identify_1) ; dérivé du `unique_id` du registre et du nom de
  l'entité, jamais du compteur `_2` de Home Assistant ; une entité désactivée
  ou sans nom est laissée ; un nom déjà pris est signalé (`waiting`), jamais
  forcé.
- **L'interrupteur des capteurs naît allumé** : une aide neuve lit off, et
  off est le mot de la famille, pas celui du fichier — le chef d'orchestre le
  sème une fois (`knobs`, comme la position), puis le garde tel que la famille
  l'a mis. Trouvé en direct : les trois pièces inertes après la première
  convergence.
- **Les fantômes du registre** (13.34 g) : une entité que la maison a frappée
  (unique id `regie_*`) et qui lit `unavailable` — un paquet rendu une fois et
  disparu : les éclairages au mouvement de la forme de 0.16, l'occupation d'un
  parking — est retirée du registre ; une vivante, ou celle d'une personne,
  n'est pas à nous.
- Un fichier inclus se valide contre le schéma STRICT, les champs des packs
  dedans (`dark_below` est au pack lighting) ; la première passe relâche la
  pièce comme elle relâchait la chose.
- La maison témoin : l'entrée sent (`dark_below: 15`), son capteur sans
  `lights:`.

## 0.16.3 — le test de l'orage rattrape la forme (2026-09-04)

La porte rouverte par 0.16.2, la CI a couru jusqu'aux tests et s'est arrêtée
sur le seul rouge qui restait : `test_lightning_glitch_neon_fire` affirmait
encore l'orage d'AVANT 0.12.2 — trois à six répétitions tirées au sort et un
noir de 2 à 9 s pour finir — alors que la forme est un arc joué `passes` fois
(une par défaut) et se ferme sur un apaisement de 1,5 à 3 s ; le test de
0.12.2 (`test_lightning_keeps_the_room_alive_between_the_strikes`) le
verrouillait déjà, l'ancien bloc n'avait pas suivi. Le bloc affirme la forme
d'aujourd'hui. Aucun code du produit ne change ; 0.16.2 reste publié et n'est
simplement pas à épingler — la première version verte de la CI depuis 0.15.0
est celle-ci.

## 0.16.2 — la porte de l'intégration continue rouvre (2026-09-04)

Tom : « can we fix the CI for the fonts ? ». Le garde `no-environment` sortait
en 1 sur main depuis 0.15.1 et chaque emploi derrière lui était sauté — lint,
tests, la maison témoin, la collection, l'image : cinq releases sans un test
lancé par la CI (0.16.1 y aurait laissé une ligne trop longue). Quatre causes,
aucune n'était un environnement : les trois licences OFL des polices nomment
`scripts.sil.org` — un texte de licence se garde tel quel, donc `sil.org`
rejoint les dépendances déclarées du garde, une fois ; une ligne du CHANGELOG
qui le citait ; et le test des adresses matérielles de 0.9.3 employait une
vraie MAC et un vrai EUI-64 — remplacés par les réserves de documentation de la
RFC 7042 (`00:00:5E:00:53:xx`, et pour l'EUI-64 `00:00:5E:EF:10:00:00:xx`, que le
garde apprend sous les deux formes où huit octets se lisent : six groupes et
huit). `sh tools/no-environment.sh` répond `clean` ; ruff et les tests passent
localement ; la CI dit le reste.

## 0.16.1 — une porte sur un mur partagé reste à la pièce qui l'a déclarée (2026-09-04)

Lu au premier `plan pull` après le ré-ensemencement de 0.16 : Tom avait
déplacé huit points dans l'atelier et pas une porte, et le pull réécrivait
quatre portes des Douches, de La Piaule, de L'Atelier et des Waters dans le
fichier du Passage, sans leur `to:`. Une porte posée sur un mur que deux pièces
partagent est SUR LES DEUX CONTOURS, à zéro centimètre de chacun ; le pull la
donnait à la première aire de la liste de l'éditeur, une liste que le
ré-ensemencement venait de réécrire dans l'ordre de la maison. Un aller-retour
ensemencer-puis-tirer sans rien toucher n'était pas l'identité. La règle
désormais : **la pièce dont le bloc déclare déjà une ouverture à cet endroit la
garde**, quel que soit l'ordre des aires ; une ouverture neuve va à la pièce la
plus proche, la première dessinée à égalité. Et `to:` suit l'ouverture posée au
même point (à une main, 15 cm), jamais le même rang dans la liste — une porte
dessinée avant elle dans l'éditeur ne lui volait son `to:` que par accident de
rang. Un test qui met la porte du salon sur le mur de l'entrée, l'entrée listée
première, la liste des ouvertures renversée et une porte neuve insérée devant.

## 0.16.0 — le brouillon suit les fichiers (2026-09-04)

Tom, au matin, après l'installation : les choses posées par la convergence
(les capteurs, les télécommandes, les étoiles, les six du Passage) étaient
dans les fichiers de pièce et PAS dans son éditeur — `apply` ensemençait
l'atelier UNE fois et seul `plan push` le ré-ensemençait, à la main. La règle
désormais : **à chaque convergence le brouillon suit les fichiers, SAUF s'il
tient des retouches pas encore tirées** — alors la convergence le dit et garde
le travail de la personne (`hand` quand les fichiers ont bougé aussi : les deux
vérités attendent le pull). Jamais l'autre sens : les fichiers changent par
`regie plan pull`, un geste de la main. Pour distinguer un geste de la personne
d'un mouvement des fichiers, le chef d'orchestre se souvient de ce qu'il a
ensemencé en dernier (`<root>/.regie/plan-seed.json`, écrit par `apply` comme
par `plan push`) et compare le brouillon et les fichiers à cette mémoire sous
leur forme normale — ce que le pull LIT : une pièce par son id, une chose par
son entité, une ouverture par ce qu'elle est et où elle est, les murs, tout
arrondi au centimètre ; jamais les ids, l'éditeur les refrappe à chaque Save.
Le pas `workbench` dit le chemin en quelques mots (*2 thing(s) placed (…), the
walls*). Un brouillon sans carte de plan est ré-ensemencé (rien d'une personne
à garder) ; un atelier dont le chef n'a pas la mémoire (ouvert avant 0.16)
n'est jamais écrasé — `hand`, `plan pull` si c'est votre travail, puis `plan
push`. Trois tests de plus.

## 0.15.1 — un point posé reste où on l'a posé (2026-09-03)

Lu au premier aller-retour complet : le capteur d'air du Passage, posé côté
Cantine par le mot de Tom, a été RETIRÉ par le pull comme un souvenir périmé —
la règle de 0.14.3 (un point gardé hors du nouveau contour est retiré)
s'appliquait à tous les points. Elle ne s'applique qu'aux points GARDÉS (une
place que rien ne remplit) ; un badge qu'une personne a posé est écrit là où
il est, hors contour ou non, et c'est `check` qui le dit. Un test de plus.

## 0.15.0 — les murs sont ceux qu'on a dessinés (2026-09-03)

Tom, devant l'onglet : *« seems that you didn't took the plan I made, notably
some walls don't exist between le passage, la cantine and QG, keep the walls
as I design them »*. Le moteur DÉRIVAIT les murs des contours des pièces —
faux pour un plan ouvert, où une pièce finit sans mur. Le mur devient une
déclaration de la maison : le bloc `plan:` a son propre fichier (`include:
plan: plan.yml` — le cadre, le dessin, et `walls:`, des segments droits dans le
cadre), la carte dessine exactement ceux-là ; sans `walls:`, les arêtes des
contours les remplacent comme avant. `regie plan pull` écrit les murs du
brouillon dans ce fichier (`--plan`, par défaut l'include) et garde le reste
de ses octets ; `pull_walls` arrondit au centimètre. La maison témoin dessine
sept murs. Trois tests de plus.

## 0.14.4 — l'onglet Plan est un panneau (2026-09-03)

Tom : *« I prefer the display in l'atelier du Plan page than in the page you
provided »*. L'onglet de la famille était une vue en sections — la carte sur
deux colonnes, une carte d'indication dessous ; l'atelier est un panneau, la
carte seule qui remplit la page. L'onglet est un panneau lui aussi ; le mot
d'indication (« maintenir une pièce ouvre sa page ») quitte la page pour la
documentation.

## 0.14.3 — un point gardé suit la pièce, ou s'en va (2026-09-03)

Lu au premier vrai `plan pull` : les deux cellules échangées dans l'éditeur, et
le point du plafonnier d'une pièce dont le rôle n'est pas encore rempli resté
là où était l'ANCIENNE cellule — hors du nouveau contour. Un point gardé (une
place que rien ne remplit) qui tombe hors du nouveau contour de sa pièce est
retiré et nommé : un point hors de sa pièce est une mauvaise réponse, pas un
souvenir. Un test de plus.

## 0.14.2 — le brouillon lu comme l'éditeur l'écrit (2026-09-03)

Lu au premier `plan pull` réel : l'éditeur, à Save, refrappe chaque id
(`area_…`, `item_…`, `door_…`) et garde le lien vers l'aire de Home Assistant
(`haArea` : `salon`, `cuisine`, `les_douches`… — l'id adopté par alias, ou fait
depuis le label) et le nom. Le pull ne trouvait aucune pièce et n'écrivait
rien : 63 notes, zéro fichier. Une pièce est trouvée par n'importe lequel de
ses mots — son id, son label, ses alias — slugués comme Home Assistant fait un
id (`slug`, NFKD → ascii → minuscules → `_`). Une chose est trouvée par
l'entité que le moteur dérive OU par celle que sa ligne nomme (`entity:` — le
Denon, la hotte : un `kind` inconnu du produit ne dérive rien). Une adresse
Zigbee dans un id d'entité nomme la chose sans la placer (une note qui dit
quoi écrire). Une pièce dessinée deux fois garde le premier contour. Un test de
plus, sur la forme exacte lue.

## 0.14.1 — l'atelier s'ouvre, et la carte est surveillée (2026-09-03)

Lu à la première convergence : `lovelace/dashboards: unknown_command`. La
collection des tableaux de bord liste sous `/list` (la collection de stockage
générique) ; seule celle des ressources répond sur son nom nu, et 0.14.0 avait
généralisé l'exception. Le pas `workbench` lit `lovelace/dashboards/list`.

**La carte est surveillée, comme du code** (Tom : *« we will get auto updates
from HACS I think »* — HACS notifie, il n'installe pas seul ; ici la
notification sans le bouton) : `tools/vendor-watch.sh` compare la dernière
release d'easy-floorplan avec ce que VENDOR.md porte, et le workflow
`vendor-watch` ouvre chaque lundi une pull request qui apporte le fichier, son
sha256 et la version dans l'URL. La PR est la notification ; la fusionner est la
lecture ; la release et l'épingle restent à une personne.

## 0.14.0 — l'atelier du plan : l'éditeur est le brouillon, les fichiers sont le dessin (2026-09-03)

Tom : *« it will be better if I can edit it myself using the editor cause there
is a lot to edit and I have the real vision »*. Le tableau de bord de la famille
est rendu depuis les fichiers et ne s'édite pas en place ; l'éditeur de la carte
(glisser-déposer : murs, portes, ampoules) veut un tableau de bord en mode
storage. Le chef d'orchestre en ouvre donc UN — **« L'Atelier du plan »**,
`/regie-atelier`, administrateurs seulement — ensemencé UNE FOIS avec la carte
telle que les fichiers la dessinent (pas `workbench`). Il n'est jamais
ré-ensemencé par `apply` : un brouillon appartient à une personne.

**`regie plan pull`** lit le brouillon (`lovelace/config`) et **réécrit le bloc
`plan:` de chaque fichier de pièce, et rien d'autre** — chaque autre octet du
fichier est gardé, un fichier sans bloc en reçoit un à la fin. Ce sur quoi il
s'appuie : une aire est une pièce par son id ; une chose est retrouvée par son
entité (le sélecteur de l'éditeur en pose une) ou par son id (le nôtre) ; une
ouverture appartient à la pièce sur le contour de laquelle elle est posée (à
15 cm près) ; `to:` est gardé de l'ancien bloc par position ; tout est arrondi au
centimètre ; les places sortent dans l'ordre du layout, les rôles dans celui de
la pièce. Ce qu'il ne peut pas placer est NOMMÉ (une aire qui n'est pas une
pièce, une chose qui n'est pas de la maison, un rôle sans layout et sans point),
jamais jeté en silence. **`regie plan push`** ré-ensemence l'atelier depuis les
fichiers, et le dit : le brouillon qu'il tenait disparaît. Un contour se déplace
par les coins de la PIÈCE (l'aire), pas par les traits de mur : les murs sont
redessinés depuis les contours.

Quatre tests de plus : l'atelier ouvert et ensemencé une fois (le brouillon
survit au passage suivant), l'aller-retour sans perte, les gestes de l'éditeur
(une ampoule déplacée, une porte dessinée, une chose ajoutée par l'entité, une
aire et une chose inconnues nommées), la réécriture d'un fichier à l'octet près.

## 0.13.2 — la carte est une ressource, jamais un module de l'index (2026-09-03)

Lu sur Firefox et sur le téléphone, la carte du plan répondait « Configuration
error » sans un mot : le module s'importait, s'exécutait jusqu'à sa dernière
ligne (`customCards` la nomme, son Lit est compté), et
`customElements.get('easy-floorplan-card')` restait vide. La raison est dans
le frontend de Home Assistant : sa première ligne installe le polyfill
`scoped-custom-element-registry`, dont `get` et `whenDefined` ne lisent que
LEUR table. Un module importé par l'index (`extra_module_url`) court contre
l'application ; quand il gagne — le service worker le sert depuis son cache —
il définit son élément dans le registre NATIF, que le polyfill ne consulte
jamais : l'élément existe et le frontend jure qu'il n'existe pas. Le harnais
de la veille passait dans trois moteurs parce qu'il n'avait pas de polyfill.

La carte est donc une RESSOURCE Lovelace, que le frontend charge après son
propre démarrage, donc après le polyfill, à chaque fois : `apply` gagne un pas
`resource plan` (`lovelace/resources` sur le websocket — un seul enregistrement,
clé sur le chemin du fichier ; la version dans l'URL, `?v=1.6.1`, fait d'un bump
un fichier neuf pour tous les caches ; une ancienne URL est réécrite ; une
maison sans plan n'en possède pas). Le bloc `frontend:` ne porte plus que la
peau. Un `haArea` faux (l'id d'une aire chez Home Assistant est celui du chef
d'orchestre, `salon` et non `living_room`) est retiré des aires. Deux tests de
plus sur le pas, un harnais headless dans les notes.

## 0.13.1 — une ambiance lue s'écrit comme une pièce l'écrit (2026-09-03)

Lu sur le cerveau, La Cantine toute éteinte : `regie look` sortait
`essai: {label: Essai, main: false, table: false}` — une seule ligne en style
flux, et `off` épelé `false`. Le dumper YAML replie une scène de scalaires
sur une ligne et n'a pas de mot pour `off` ; ni l'un ni l'autre n'est la
forme d'un fichier de pièce. Le bloc est écrit À LA MAIN : un rôle par ligne,
une ambiance-feuille en flux avec de l'air (`{ brightness: 30, ct: warm }`),
les places d'un rôle l'une sous l'autre, `on` / `off` nus, une couleur entre
guillemets doubles (un `#` nu ouvre un commentaire). Un test de plus, sur le
cas lu.

## 0.13.0 — le plan : la maison dessinée depuis ses déclarations (2026-09-03)

**Un onglet `Plan` à côté des pièces**, et rien n'y figure qu'un fichier n'ait
placé (guidelines 1.12). La maison donne le CADRE — `plan: { size: [979, 826] }`,
l'enveloppe extérieure en centimètres, et un dessin à poser sous les murs
(`image:`, un fichier à côté de home.yml, copié dans le `www/` du cerveau) ;
chaque pièce donne son contour (`plan.outline`, ses angles intérieurs dans ce
cadre), ses portes et fenêtres SUR ce contour (`doors:` / `windows:` — la
paroi percée est l'arête la plus proche du point ; `role:` y attache le
capteur d'ouverture, et le battant le suit), et où pendent ses choses (`at:`,
PAR RÔLE : un point pour un rôle sans layout, un point par place — les mots du
layout — pour un plafond de plusieurs lumières). Une chose dont le rôle n'a pas
de point n'est pas dessinée, et `check` le dit ; un rôle inconnu, une place que
le layout ignore, un point unique pour un rôle à places, une pièce de parking
qui se dessine : refusés ; un point hors du contour : un avertissement.

**Le rendu est easy-floorplan** (nicosandller, MIT, v1.6.1), EMBARQUÉ dans le
produit (`base/www/`, la provenance et le sha256 dans VENDOR.md) et chargé par
la même couture que la peau (`frontend.extra_module_url`) — jamais un store,
rien de téléchargé à l'exécution. Une aire par pièce liée à l'aire de Home
Assistant (un capteur de mouvement la teinte), un badge par chose placée, la
couleur et la luminosité de chaque ampoule ÉTALÉES sur le plan. Un tap sur
une pièce zoome (le geste de la carte) ; MAINTENIR ouvre la page de la pièce
(la descente) ; un tap sur une chose ouvre le panneau de Home Assistant (le
dernier barreau, 1.12). La grammaire est celle de la maison : changer de
carte un jour est le problème du moteur, pas d'un fichier de pièce.

**Le mode essai est la pièce elle-même, et `regie look` l'écrit.** On règle
les ampoules depuis le plan, on regarde le plafond, et `regie look --room
<id>` lit ce que font les lumières et l'imprime dans la grammaire de la maison
— par rôle et par place, `brightness:` en pour cent, `ct:` un mot de la
maison quand l'ampoule est à moins de 150 K de l'un d'eux (sinon le nombre),
`color:` en hexa — prêt à coller sous `scenes:`. Le pli : toutes les places
d'un rôle qui disent la même chose, dit une fois au rôle ; un préfixe dont
les places s'accordent, dit une fois au préfixe ; le reste par place, dans
l'ordre du layout. Une ampoule illisible est nommée en commentaire et laissée
de côté. Un aperçu SIMULÉ (peindre une ambiance sans toucher aux lumières)
n'est pas fait, et par choix : ces ampoules plafonnent à 4000 K et posent une
rampe en deux secondes ; un rectangle peint mentirait deux fois.

Le fichier de la maison témoin dessine deux pièces, la porte d'entrée suit son
capteur, un dessin minuscule passe sous les murs. `render` copie deux fichiers
de plus (36). 19 tests de plus.

**Reste en écart, pas de cette session :** `packs/fx/tests/test_fx.py::
test_lightning_glitch_neon_fire` échoue sur main depuis 0.12.2 (le compte de
passes est devenu `{{ passes }}`), et `tools/no-environment.sh` sort en 1 sur
main (les licences OFL des polices nomment scripts.sil.org).

## 0.11.1 — how a card leaves the ground is the theme's to say (2026-09-02)

Caught by reading the rendered theme rather than trusting the library file:
`nuit` came out with **`ha-card-border-width: 1px` and the plate's inset
highlight**. Both were hard-coded in the engine, written when the only skin was
the industrial one — so the theme that exists precisely because *a card should
separate from the ground by lift and not by a line* rendered with a line.

`border:` and `shadow:` are the theme's own words now. `shadow` names one of
four: **`plate`** (a hairline on the top edge and a hard line under it — wants a
border beside it), **`lift`** (shadow alone, no border), **`glass`** (a lift with
a highlight, for a translucent card), `none`. Nuit is `border: 0` + `lift`,
Verre `1` + `glass`, Atelier `1` + `plate`.

The lesson is the older one: **a default written for the only case there was
becomes a wrong answer the moment there are two**, and the file that declares a
design cannot be trusted until the thing it renders is read back.

203 tests — the new assertions ride the tests that already existed.

## 0.11.0 — a shelf of skins, and Nuit on it (2026-09-02)

The skin that shipped this morning was **industrial on purpose** — painted
steel, plates with a 1 px edge, a square icon key, Oswald uppercase — and the
first thing its house said after living with it was that it did not look modern.
It was not meant to; a breaker panel is not a 2026 app. But a house should not
have to write forty colours to find that out.

**`house.theme` gains `use:`.** The product now carries a **library** of whole
themes (`src/regie/themes/*.yml`) and a house picks one:

```yaml
theme:
  use: nuit
```

Everything beside `use` overrides what that theme says, and **the palettes merge
key by key** — repaint `lit` and every other colour stays Nuit's. Without `use`
a house still declares the whole skin itself, validated exactly as before. The
library holds the *design*, the house holds its *deviations*: the same split as
the packs. `check` prints what is on the shelf, and an unknown name is refused
with the list rather than rendering a house with no skin.

**Three on the shelf:**

* **`nuit`** — soft dark, and the one to reach for. **No borders anywhere**: a
  card separates from the ground by *lift*, not by a line, which is the single
  biggest difference between a modern interface and a dated one. 18 px corners,
  a round icon key, a 44 px dimmer a thumb can catch, and air between things.
  **Manrope** in sentence case with tight tracking. One warm amber means *a
  light is on* and nothing else wears it; one calm blue means *you can press
  this*.
* **`verre`** — Nuit's geometry with **translucent cards over a coloured glow**.
  `--ha-card-backdrop-filter` is a variable Home Assistant reads itself, so the
  frosting is configuration and not code; `blur:` in a theme sets it.
* **`atelier`** — what 0.10 shipped, kept whole. It belongs on a wall panel.

Manrope 400/500/600/700 joins Barlow and Oswald in `base/fonts/` (OFL, beside
their licences). **Which faces get embedded is still derived** from the stacks a
theme names — a house on Nuit ships four faces and no Oswald.

Two smaller things the library needed: a palette colour may now be `rgba(…)` as
well as a hex (glass has to be translucent), and the theme file's *name* comes
from the resolved theme rather than the raw block, so `use: nuit` with no `name:`
renders `themes/nuit.yaml` instead of failing on a key the house never wrote.

203 tests.

## 0.10.3 — `default()` does not catch a None (2026-09-02)

0.10.2's own fix, read off the live house ten minutes later: **`La Cantine —
None`**. A place group whose prefix the room has *not* named came back from
`dict.get` as `None`, and Jinja's `default()` filter replaces the **undefined**,
not a null — so the fallback never ran and the null rendered as the word.

`or` instead, which is what was meant. And the reason the suite said nothing: the
witness house names **every** prefix it groups, so the fallback branch had no
example. It has one now — a role whose layout groups a place the room never named
— and the test also refuses the string `None` anywhere in a friendly name.

202 tests.

## 0.10.2 — a place is called one thing (2026-09-02)

Read off the live house an hour after 0.10.1 landed. The dashboard called the
ceiling's three groups **Spots TV · Rangée · Spots canapé** — the room's own
`places:` — and the entities themselves were still called *Plafond front*,
*Plafond row*, *Plafond back*. Nobody sees it on a card, which overrides the
name; they see it the moment they tap a group that has no page of its own and
Home Assistant's dialog opens with the machine word in its title. **One fact,
rendered in two vocabularies** — the friendly name now comes from `places:` too,
and falls back to the prefix only when the room has not named it.

Beside it: a thing with no `label` is named by its **kind** wherever it is
listed, never by its raw id — `Le Carton` was printing `zigbee` for the
coordinator that has no entity of its own.

## 0.10.1 — a release carries its own pin, and now something proves it (2026-09-02)

0.10.0 was tagged with the `engine` role still installing **v0.9.3**. A fleet
that pinned the new collection got the new roles and the *previous* engine, so
the converge stopped exactly where it should have — `check` refused the house's
new `places:` before rendering a single file — but for a reason nobody would
guess from the message.

This is 0.5.1's lesson repeating: that release bumped the same default by hand
and wrote it down, and writing it down was not enough. **The package's version
and the role's `regie_version` are one fact**, and a test now says so — the two
files are read and compared, so a release that forgets its pin fails in CI
instead of on somebody's brain.

## 0.10.0 — the descent, and a skin the house owns (2026-09-02)

**The dashboard was one page.** Every room an `entities` card, every card the
room's whole list — eight rooms and thirty-three lights stacked into six phone
screens, and nothing on it said where a light *was*: `Plafond 1` … `Plafond 6`
sat flat beside the TV spots and the couch spots. What the family needed was a
room's lights as a group with every one of them still reachable, and Home
Assistant 2026.8.3 ships **no collapsible row** — the row types are divider,
section, buttons, conditional, weblink, attribute, perform-action, and the one
everybody uses for this is a third-party card. So a "dropdown" here is a page.

**The descent.** One page per rung: the house · a room · a group of lights · a
place inside it · the bulb. **A page answers one question and offers one way on;
it never shows what the page below it is for**, which is why a flat of
thirty-three lights now opens on a single screen with no scrolling. The last
rung is Home Assistant's own light panel — the wheel, the colours, the
favourites, the history — and the engine hands over rather than redraw it.

Two rules give it its shape, and both are in `dash.py` beside the code:

* **One row, two gestures.** The round icon toggles what the row names; the row
  itself walks down. `icon_tap_action: toggle` and `tap_action: navigate` on one
  tile — native, no third-party card anywhere.
* **A step with one way on is not a step.** A room whose single role holds every
  light it has does not draw that role (the room group already *is* it); a group
  of two or three bulbs is drawn where it stands, its own bulbs under it, rather
  than earning a page nobody wants to open. Four things, or places inside it,
  and it becomes a page (`NAV_PAGE_MIN`). A group is never a dead end either way.

**Three new words, all in the room's own file — each one the house saying what
it wants rather than the engine guessing:**

* **`pinned: true`** on a scene puts that look on the room's page. Everything
  else waits one tap away on the room's `looks` page, applied by hand — `off`
  among them, last. Nothing is promoted because the engine found it interesting.
* **`places:`** under a role names what a layout's prefixes ARE. Those prefix
  groups were already real light groups, made for the scenes since 0.7.0; naming
  them was all that was missing to put them on a card. `check` refuses a word the
  layout does not know.
* **`parking: true`** on a room: things wait here for a room and a role. **No
  scene, no default, no automation** is rendered for it and `check` asks it for
  none — while its things stay visible, because a bulb with no place is still a
  bulb somebody wants to try. `check` refuses the two contradictions it can be
  written into: a parking room that declares roles, scenes or defaults, and a
  thing that carries a `role` while it is still in there.

**Acting and tuning are different pages.** A room's page is what you press now;
its cog opens the room's own settings — the looks it defaults to, its effects'
kill-switches, and **the health of its things**, which existed nowhere before:
`sensor.<room>_offline` counts the room's own lights that are not answering.
Every entity it names is one the house minted itself (`light.<thing>`), so this
can never count a name that never existed — a battery level, by contrast, is NOT
derivable (Zigbee2MQTT mints that entity id at the interview, from the radio
address, exactly as 0.8.1 found for the lights) and is deliberately absent.

**And a skin the house owns (`house.theme`).** The palette says what a colour
IS — the ground, a plate, its edge, the ink, what you press, what is **lit**,
what is wrong — and the engine maps those eight words onto the forty-odd CSS
variables the frontend reads. The house never writes
`--state-light-active-color`. Geometry comes with it because it changes the feel
more than any colour does: a card's radius (a floating pill, or a plate with an
edge), a tile's icon radius (a round dot, or a square key), the height of a
feature bar (a hint of a slider, or a fader a thumb can catch). Light and dark
are separate palettes, and the plate's inset highlight differs by mode because
the light does.

**The typefaces are the one thing a theme cannot do alone:** it may NAME a
family but not load one, and the only face Home Assistant ships is Roboto. The
product carries a few (Barlow, Oswald — OFL, in `base/fonts/`) and renders the
ones a stack names into the brain's own `www/` as one ES module of `@font-face`
rules with the data inlined, loaded by `frontend.extra_module_url`. Nothing is
fetched at runtime and **the family's phones never call a font server**. Which
faces get embedded is DERIVED from the stacks, never listed twice.

`apply` sets the theme as the default for both light and dark, for everyone who
has not chosen one of their own — and a theme the brain has not read yet
**waits** (0.7.3's rule) rather than being named: naming a theme that is not
loaded is how you hand a family a blank interface.

**YAML 1.1's booleans, twice in one afternoon.** `off` in `labels/*.yml` had
been parsed as the boolean `false` since 0.4 — so the standard look's name was
never found and `off` printed as its id; `Off` in the English file was a boolean
value too. It had never shown because no card had ever printed that scene's own
label until the `looks` page did. Both are quoted now. The palette then walked
into the same trap from the other side, and the answer there was different: the
colour of a lit light is `lit`, not `on`, because **a key that has to be quoted
to mean what it says is a bad key** — a house writes this file by hand.

**And one the descent's own tests found, latent since 0.1:** `when:` was
honoured for the profile's rows and the packs', **never for the base's** — no
base row had ever carried one. The skin gave the base its first, so a house
declaring no theme did not quietly skip the file, it died rendering
`{{ data.house.theme.name }}` against a house that has no theme.

The dashboard is built as a structure (`dash.py`) and rendered through
`to_block`: four levels of nested Lovelace YAML written by hand in a template is
indentation, not design. A pack still contributes a card of its own — with no
`each` to the house's first page, `each: areas` to that room's page — and the
contribution is parsed rather than pasted, so a pack whose YAML does not load
says so at render instead of in the family's browser.

202 tests.

## 0.9.3 — a hardware address is as long as the thing says (2026-09-02)

**`pair --matter` proposed a row `check` then refused.** The walk's Matter half
reads a node's hardware address out of its own diagnostics and writes it into
the row as `mac`; the schema demanded six bytes. **A thing on Thread reports an
eight-byte EUI-64**, so every Thread thing walked came out with a row the engine
rejected — the two halves of the same product disagreeing about what an address
is, and only a real Thread device could say so. Every Matter thing before this
was Wi-Fi, with a six-byte MAC, and the walk had never been run past a border
router.

`$defs/mac` now accepts six **or** eight bytes. It is referenced in exactly one
place — a thing's `mac` — so nothing else widens. Lowercase and the two exact
lengths stay the whole vocabulary: a seven-byte address, a nine-byte one, or an
uppercase one is still a fault.

Why the address and not the serial: `apply` keys a Matter device on its serial
when it has one and on this address otherwise, and most Thread things have no
serial at all (five of the six IKEA things walked on 2026-09-02 report none).
The address is the only key they offer.

189 tests.

## 0.9.2 — the switch is the only truth about a walk (2026-09-02)

Found by reading the live house after a converge: `input_boolean.<room>_<scene>_drift`
read **on** and nothing was walking. A converge re-renders and reloads the
scripts, which kills the loop; the helper survives, so the look sat frozen
while claiming to move. A restart of Home Assistant did the same.

The drift was started in one place only — the scene's own script. It is now
started by **the switch**, through an automation that fires when the helper
goes on and when Home Assistant starts, conditioned on the helper being on.
So the helper is the whole truth: on = walking, off = still, at any moment and
after anything. It is also what makes the switch usable *as a switch* — turning
it back on from the settings view now does what it says.

## 0.9.1 — a look you can press (2026-09-02)

A room's card had two buttons — *on* (through the room's default look) and
*off* — and no way to reach any of the looks the room actually has. Every
scene was a script nobody could see. **The card now carries the room's looks
as buttons**, in the order its file writes them.

For that to read as anything, a look needed a name and a face:

- **A standard look is translated like a kind is.** `day · soft · evening ·
  night · cinema · game · alarm · cooking · focus · low · party · guest ·
  morning · reading · relax · bright` have labels in `labels/<lang>.yml`, so
  a house that writes `cinema:` gets *Cinéma* on a French card for free. A
  look a house invents falls back to its id and says its own `label:`.
- **And it wears a standard icon** (`SCENE_ICONS` — an icon has no language,
  so it lives beside the code and not beside the words). A row of buttons that
  is eight identical palettes is not a row anyone can read.

Both are defaults: `label:` and `icon:` on the scene still win.

## 0.9.0 — a look reaches its places, and a look may move (2026-09-02)

Three things a real ceiling asked for, in the order the room asked them.

**A scene has an identity.** It was a bare mapping of roles, so every script
came out as *"Le Salon — game"* — the raw id — with one icon for all of them
and no way to tell a look from another except by reading it. A scene now
carries `label`, `icon` and `tags:`, the last being what the UI, a scenario
and later the AI pick a look by, the same word `fx` shapes already use. Those
four keys can never be role names, and `check` says so if a room tries.

**A look may name the PLACES inside a role.** Twelve ceiling lights under one
role got one value between them, so "the spot above the couch is off" and "the
ceiling is a gradient" were both unsayable. A look's mapping may now use the
role's own `layout:` words — a place, or a prefix several of them share — each
overriding the base the look sets for everything it did not name:

```yaml
party:
  label: Fête
  tags: [social, dynamic]
  main:
    brightness: 12                            # what every unnamed place takes
    front: { color: "#0096ff", brightness: 6 }
    back_center: off
```

Still by role, still no entity id: a prefix aims at the group its places
already have. The places are the ones the room **declares**, not the ones the
walk has paired — an empty place renders nothing and is a hint, like a role.
`check` refuses a word the layout does not know (it used to be swallowed in
silence and read as a plain `on`) and refuses a place named beside the prefix
that already speaks for it, which would send one bulb two looks in a breath.

**A look may MOVE, for as long as it holds.** `fx` is transient by design —
snapshot, run, restore. Some looks are not: they are alive while you are in
them. `run:` gives a scene a sustained effect, and the first shape is `drift`,
a slow colour walk:

```yaml
  run:
    drift: { role: main, places: row, band: [190, 330], period: [80, 175], step: 2.5 }
```

Every place walks the band on **its own period**, so no two are ever in step
and the ceiling never falls into a pattern. It is **stateless**: a hue is a
pure function of the clock, so nothing is stored, nothing accumulates drift,
and a brain that restarts mid-walk resumes exactly where the time says. Any
other look of the room stops it before setting itself — a moving ceiling
belongs to one look — and the loop's condition **is** a helper on the settings
view, so the kill-switch is not bolted on, it is the mechanism.

**Two properties of real bulbs, measured in a room and now in the code.**
Brightness is never sent by a drift: a level command **aborts the colour ramp
running inside the bulb**, which is what made the first attempt look ragged.
And a colour command needs time to *land* — below ~2 s a new one aborts the
last, so smooth is **slow steps, not many steps** (0.5 s was visibly dirty,
2 s clean). `check` stretches a step below its backend's colour floor and says
so, the way an fx shape is stretched. The floor is the target's, not the
house's: 2 s where a place is Zigbee.

## 0.8.1 — a Zigbee thing wears its name in Home Assistant too (2026-09-01)

**The bug this fixes had made every scene in a real house a no-op.** A look is
rendered by role against `light.<thing id>`; a role's group lists the same
names. In a house whose lights came through the Zigbee walk, not one of those
entities existed — every group read `unavailable`, and `script.<room>_<scene>`
turned nothing on or off. Read from Home Assistant's own registry, a bulb was
`light.0x8c8b48fffe68957a`.

**Why, and it is worth writing down.** Home Assistant mints an entity id
**once**, when a device is first announced. The bridge announces a thing at
its **interview** — while its friendly name is still its radio address. `pair`
renames it a moment later; the *device* follows (which is why the UI reads the
right label and nothing looks wrong), but an entity id belongs to the user, so
the address sticks for ever. A Matter thing is commissioned already named,
which is why those came out right and these did not — the same conductor, two
orders of operations.

`apply`'s device step already did exactly the right thing: room a row's
device, name it, and rename the entity of the thing's own domain to the
house's id. **Zigbee rows never reached it** — the step selected rows carrying
a `serial`, a `mac` or an `integration:`, and a Zigbee row carries an `ieee`.

- **`device_of` learned the radio address**: a Zigbee row matches the device
  whose identifier is its `ieee`, alone or behind the instance's prefix
  (`zigbee2mqtt_0x…` — the prefix is the instance's, not the protocol's, so
  either form matches).
- **The step's rows now include `ieee:`.** A Zigbee thing is roomed, named and
  its entity renamed like every other thing; its diagnostics (linkquality,
  battery) are untouched, as before.
- Unchanged where it was already right: a device that is **two** entities of
  the thing's domain is roomed and named but never renamed — which one would
  be the row? — and a row whose device is not there yet is skipped in silence.

Landing this on a house that has already walked is a one-time move of every
Zigbee entity id, and the report names each one. Recorder history keyed on the
old id does not follow.

## 0.8.0 — the brain learns the border router (2026-09-01, W1b-thread)

The Thread mesh's plumbing landed on the fleet's side the same day: an
SLZB-MR4U running OpenThread on its own second radio, holding the house's
network, watched. What was still missing is the half only the conductor can
do — **Home Assistant's `otbr` config entry**, pointed at the REST API the box
serves on the lane. Nothing can be commissioned onto a Thread network the
brain has never been introduced to.

**A `thread:` block, mirroring `zigbee:`** — hardware the house has, not a
pack. The dataset is not in it and never will be: the key, the PAN ids and the
mesh-local prefix are minted into the secrets and pushed onto the router by
the fleet.

```yaml
thread:
  network_name: maison-temoin
  channel: 15
  border_routers:
    - { id: main, thing: coordinator_main, port: 8080 }
```

The address comes from the thing the row names — the same seam as a
coordinator, because on a two-radio box it is literally the same thing: one
row, one reservation, one alias, two radios.

**The guard is the feature.** Home Assistant's `otbr` flow reads the router's
active dataset when the entry is made, and **on a router holding none it MINTS
a network of its own** — a random PAN id, a generated name, a key nobody wrote
down. The day a border router is factory-reset, an innocent converge would
hand the house a Thread network it cannot reproduce. So `apply` reads the
router's `/node` first and introduces it **only while it is already holding
the house's network**; anything else `waits`, saying which network it actually
found. The house's dataset goes on before anything is commissioned, never
after, and this is that sentence made mechanical.

A router that is off, or that holds the wrong network, **waits — it does not
fail the fleet** (0.7.3's rule): a box on the lane is not the fleet's health,
and the watcher is what goes red.

**`check` gained two refusals the house is the only one that can make:**

- **Thread and Zigbee may not share a channel on one box.** Two 802.15.4
  meshes, two aerials centimetres apart, one channel: things drop and nothing
  logs a cause. Home Assistant has a collision check of its own, but it only
  ever fires for ZHA behind a multiprotocol add-on — never for a house running
  Zigbee2MQTT. Nothing else was watching it.
- **A border router with no `matter` pack behind it** is a mesh nothing can
  join: a Thread thing reaches the brain through the Matter fabric.

**Two things the wire taught us**, both live on SLZB-OS v3.3.1:

- **An unknown path answers `200`, with a body that says 404.** A status code
  proves nothing on this firmware — the network name is read out of the body,
  and a body carrying none is *no border router at this door*, not a network
  named `None`. (The same trap fools `python-otbr-api`'s key-format probe,
  which reads `/api/actions`: it concludes camelCase where the box answers
  PascalCase. Harmless on the read-only path the entry needs — reads are
  normalised either way — but it means this house's dataset can only ever come
  from the fleet's play, never from Home Assistant's UI.)
- **The keys come back PascalCase** where the same REST API upstream has
  spoken camelCase since Sept 2025, so the reader takes either spelling rather
  than pinning the one box we own today.

`regie status` prints the border router, its network and its channel. 174
tests.

## 0.7.3 — a thing that does not answer waits; it does not fail the fleet (2026-09-01, W1's walk)

One bulb, unscrewed from its socket to reset another one in it, **failed the
whole converge** — and every play after it:

```
group/members/add: … 0x8c8b48fffe68d128 … Timeout after 10000ms
```

Group membership and bindings are written into the **thing's own tables**,
over the air. A bulb out of its socket, a remote whose battery died, anything
out of range: it answers nothing and Zigbee2MQTT reports a ZCL timeout. That
is the thing waiting, not the house being wrong.

- **A per-thing radio call degrades to `waiting`** and the run carries on —
  `it does not answer its radio (a ZCL timeout) — unpowered, out of range or
  asleep; the next apply writes it`. Its neighbours still land, the room's
  group is still made, and the drift is in the report rather than in a
  stack trace.
- **An instance-level call still fails loudly** (adding or renaming a group):
  that is our own shape being wrong, and it must not be swallowed.
- The room's group reads `ok` only for what actually answered; the silent
  ones keep the step honest at `waiting`.

## 0.7.2 — the conductor waits for a door being restarted under it (2026-09-01, W1's walk)

The converge renders Zigbee2MQTT's files, `up` restarts it when they
changed, and `apply` follows immediately — but the frontend binds its socket
seconds after the unit starts. So the connection was REFUSED and **the whole
mesh half was skipped** (names, the room's group, every binding) while the
run still reported success: `~ zigbee main: … Connection refused — tried
again at the next apply`. Any converge touching a Z2M file needed a second
one, and nothing said so out loud.

- **`Z2M.open(wait=…)`** retries while the door is *refused* — a socket not
  listening yet — and still fails at once on anything else, which is a door
  that is wrong rather than late. The conductor asks for 60 s; `check` asks
  for none.
- **The suite keeps no patience** (`conftest`): a test meets a door that is
  simply absent, and a minute of waiting each is a suite that hangs — found
  the hard way, three containers still spinning. The wait has its own test
  instead: refused twice then answered, and `wait=0` failing on the first try.

## 0.7.1 — a rendered group is the API's to leave alone (2026-09-01, W1's walk)

Found with thirteen bulbs in the mesh and the converge dying on the first
room's group: **`apply` must never `group/add` a group its own render has
already declared.**

- **The mechanism, read from Zigbee2MQTT's own code.** `groups.yaml` is
  where a group's *name* lives, so `settings.addGroup` refuses a name the
  file already carries — *"friendly_name 'living_room' is already in use"* —
  and the converge fails there. Meanwhile the **radio's** group object does
  not exist yet, so `bridge/groups` is empty and the old code read that
  emptiness as "not created". Both halves were telling the truth about
  different registers.
- **The group is made by its first member.** `zigbee.js` creates the
  herdsman group lazily the first time the name is resolved — *"If group
  does not exist, create it (since it's already in configuration.yaml)"* —
  which the `group/members/add` that follows already does. So the fix is a
  deletion: declare in the file, populate through the API, never add.
- **The fake was the reason the tests missed it.** `FakeZ2M` let
  `group/add` succeed, which the real one never would. It now carries
  `declared` (what the render wrote), refuses `group/add` for a name in it,
  and materialises the group on the first member — the shape of the real
  thing. 159 tests.

## 0.7.0 — the Zigbee walk (2026-09-01, W1)

The mesh half, built against a real radio and a real 2.x Zigbee2MQTT — and
the four things that were wrong in the seams 0.1 left, each found by the
thing refusing to start rather than by reading the diff.

- **`pair --room <room>`, the walk's Zigbee half.** The room is the session:
  the join window opens on the radio, a person holds the thing's reset
  button, and the thing introduces itself. Its **kind is read from its own
  interview** (`definition.exposes`: a `light` expose is a light, a `switch`
  with a state a plug, `occupancy` a motion, `contact` a door, an `action`
  enum a remote, a measured value a sensor), its vendor and model come with
  it, the name is generated (`<room>_<role>_<at>` in a layout,
  `<room>_<role>_<n>`, else `<room>_<kind>_<n>`) and **the row is printed,
  never written** — the house's file is the human's. A control that can send
  commands is proposed **bound to its room**. A light blinks and ends dark:
  it says which one it was. The window is closed again whatever happens —
  an open window is a stranger's door. `--adopt <address>` writes the row for
  a thing already in the mesh (an interrupted walk), `--time` shortens the
  window, `--coordinator` picks the radio.
- **`apply` makes the mesh match the rows.** Every thing wears its row's id
  (a live Zigbee2MQTT does not re-read its files — the rename goes through
  the API), every room with Zigbee lights has its group holding exactly its
  lights, and every `bind:` is a binding inside the mesh. A binding the house
  does not name is **removed only when its target is ours** (a room's group,
  a thing with a row): what the vendor shipped is reported and left alone. A
  thing paired with no row is reported, never removed — the pairing is not
  ours to undo. A radio that does not answer is `waiting`, not a failure.
- **A room's Zigbee group number is DERIVED from the room's id**, not
  counted. The number lives in each member bulb's own group table, so
  numbering in order would renumber half a flat the day a room gains its
  first light — every bulb still answering on an id nothing addresses any
  more, a silent break in the half that must work with the brain down.
  `check` refuses the collision.

**Four corrections that only a running Zigbee2MQTT could produce** (2.x, read
from its own source after it refused to start):

- **`!secret` is a STRING now, not a YAML tag.** Since 2.0 the settings are
  read with plain js-yaml: `network_key: !secret network_key` is an unknown
  tag, the file fails to parse, and the error names neither the key nor the
  line — only "your configuration file is invalid". The form is
  `"!secret network_key"`, and it is resolved for **five keys only**:
  `mqtt.server`, `mqtt.user`, `mqtt.password`, `advanced.network_key`,
  `frontend.auth_token`.
- **`pan_id` and `ext_pan_id` are rendered in the clear**, and that is the
  honest shape: Zigbee2MQTT takes no reference for them (its own validation
  refuses a string that is not `GENERATE`), and a Zigbee beacon carries both
  **unencrypted** — anyone with a sniffer in the street reads them. They are
  minted and kept because they are identity (the same values rebuild the same
  network), not because they are confidential. The network key, which
  encrypts every frame, stays in the secret file.
- **A group has no `devices:` and a device no `description:`** in the 2.x
  schema. Membership lives in the bulbs' own group tables (`apply` puts it
  there through the API); a key the schema does not know is dropped the next
  time Zigbee2MQTT writes the file, and the two would disagree for ever.
- **`version:` is Zigbee2MQTT's settings-schema version** (5 for 2.13), not
  ours: an older one is migrated and backed up at every start, a newer one
  refuses to boot. It moves with the image pin, in the same release.

Also: the frontend port is derived once (`coordinator.frontend_port`) instead
of in the template; `backup`, `restore`, `doctor` and `suggest` say 0.8 —
`suggest` reads a walked mesh, so it follows the walk rather than leads it.
14 new tests against a Zigbee2MQTT that mutates, so a second `apply` reading
`ok` proves idempotence instead of asserting it. 158 tests.

## 0.6.2 — a serial is any identifier a device gives (2026-08-31)

A cast speaker (the corridor's Xiaomi L05G) carries no MAC connection and
no serial_number in Home Assistant's registry — its one stable key is the
cast UUID in `identifiers`. `device_of` now also matches a row's `serial:`
against any device identifier value, so such a thing is roomed and named
like every other. Matter serials and MAC keys are untouched.

And the `no-environment` gate's own findings, excused where the value is
genuinely someone's published name, not a house's: Home Assistant's own
home-zone entity id, the JSON-schema dialect URL, a link-local address in
a test (the hatch the gate itself provides).

## 0.6.1 — settings live in Réglages alone (2026-08-31)

With `controls.panel` on, the house card (the rooms view) keeps only the
mode and the two signals — the four period times no longer duplicate there:
a setting has one home, the Réglages view.

## 0.6.0 — the family's controls (2026-08-31, W3b)

Four asks from the house's owner, one block: `controls:` — every autonomous
piece explicit, every one with an off-switch a person can reach.

- **`panel`** — the settings view (« Réglages » on the phone dashboard):
  each room's default LOOKS become selects the family edits with a simple
  form — one per daylight (`dark` / `dim` / `bright`) and one per period
  whose first choice is **`sun`** (= follow the sun, no override). Seeded
  once from the files (the knob pattern), the UI owns them after; the
  room's default sensor reads the selects. Needs daylight-first defaults
  (H34); a partial period map cannot ride a form — `check` says so
- **`presence`** — the phones drive home/away: last one leaves (the home
  zone empties, five quiet minutes) → `away`; first one back → `home`; only ever
  between those two, and only while the visible kill-switch
  (`input_boolean.presence_drives_mode`, seeded on) is on
- **`restore_default`** — a light coming back from power (the wall switch,
  an outage) takes its room's **default look**, never its last state
- **`silent: false`** — the "ne répond plus" alerts hushed (the notify
  story is a later choice); on by default in the product
- the Zigbee walk moves to 0.7

## 0.5.2 — a default is a look, a mode may be a pure flip (2026-08-31)

The house's first lived-in morning (three bulbs, one 06:30) re-cut the
vocabulary's top layer. Two rules, from the owner's own words:

- **defaults are LOOKS, daylight-first (H34)** — a room's `defaults:` may
  now put `dark` / `dim` / `bright` at the top level: the base the sun
  drives through the year with nothing to edit; period keys override their
  stretch of the day (a scene, or a partial daylight map riding the base).
  The period-first form stays valid. And a default may not light nothing:
  `off`, or a scene whose every look is off, is **refused** by `check` — a
  default is what "on" *means* when someone acts; a person's off is the
  switch or the mode, never the clock
- **`scene: none` on a mode (H35)** — entering it is a pure state flip: no
  automation renders, no light is touched (`home` = ending `away`, the
  auto-alarm's hook); `follow` still counts such a mode (it has no opinion
  to fight) — the following set is computed in the engine now (modes whose
  scene is `default` or `none`), not in the template
- the witness's night scenes became looks (a 5 % glimmer, never all-off)

## 0.5.1 — a release carries its own pin (2026-08-30)

The v0.5.0 tag's collection still said `regie_version: v0.4.1` in role
`engine`'s defaults — a fleet pinning the tag **downgraded its brain's
engine** to 0.4.1 (found live: the pin converge refused the very rooms the
overlay run had just laid). The release step that was missing, written
down: a tag bumps `pyproject.toml`, `ansible/galaxy.yml` *and* the engine
role's default `regie_version`, together. No code change.

## 0.5.0 — the Matter pack, and the walk's Matter half (2026-08-31)

A Matter thing over Wi-Fi needs no coordinator: the server beside the brain
and a phone commission it, the engine adopts it. So the walk's Matter half
lands before its Zigbee half (0.6), and with it the row every network thing
was missing — its room.

- **pack `matter`** — the Matter server (matter.js's `matterjs-server`, the
  successor of python-matter-server, archived 2026-06) as a unit of profile
  `ct`: host networking, `/data` under the root owned by the image's uid,
  the websocket and the dashboard on the loopback only
  (`LISTEN_ADDRESS=127.0.0.1` — the brain dials `ws://localhost:5580/ws`,
  nobody else has a door; Matter itself binds the host's interfaces on its
  own); pinned **1.3.3**, the line of the client library Home Assistant
  2026.8 pins (`matter-python-client` 1.3.0). The brain's unit waits for it.
  Matter runs over IPv6 on the brain's own link (link-local is enough for
  Wi-Fi things) and mDNS: the host must let both reach the brain — the
  engine cannot do that for it, `check` says so with the pack
- **the conductor makes the `matter` entry** on the loopback, keyed on the
  domain (one server); a server that does not answer is `waiting`, tried
  again next time — never a fault
- **`serial` on a thing's row** — a Matter thing's key: its BasicInformation
  serial number, the one identifier that survives a rebuilt fabric (node
  ids are the fabric's)
- **a device's room** (`apply`, step `device <thing>`): a row's Home
  Assistant device found by its serial (Matter) or its hardware address (a
  `mac` — the TV, the receiver…) is placed in the row's area and named by
  its label; the entity of the thing's own domain is renamed to the
  house's id (`light.<thing>`) when the row is one device with one such
  entity — so a scene or an effect written by role reaches a bulb the
  moment its row exists. A box that is several devices to Home Assistant
  (a TV: cast + remote) is roomed and named twice, renamed never. A row
  whose device is not there yet is skipped in silence
- **`regie pair home.yml --matter --room <area> [--role --at] [--code]`** —
  the walk's Matter half. The commissioning is the phone's (a fresh thing:
  Bluetooth, the phone puts it on the Wi-Fi, the brain's fabric takes it —
  Home Assistant's own way) or the code's (`--code`: a thing another
  controller shares, or one already on the network — the server
  commissions it over IP, no phone). Then the freshest node the house does
  not name is adopted: vendor, model, serial, its hardware address from the
  node's diagnostics, its kind from its entities — into a **proposed row**
  printed for the house file (`<room>_<role>[_<at>]`, else
  `<room>_<kind>_<n>`). Nothing is written by the engine: the row goes
  where the house keeps its rows, `apply` rooms and names from it. Two
  fresh nodes: say which (`--serial`)
- **profiles declare their `dirs`** (a path under the root, an `owner`
  among the profile's users, a `when`) — `up` makes them before the first
  start and chowns them when root; **`when: pack:<name>`** on a profile's
  template or dir renders it only when the house carries that pack
- **house `matter.only_fabric: true`** — the brain is a thing's only
  controller: `apply` removes every other fabric it finds on a node the
  house names (the phone's commissioning stack leaves a *Google LLC* fabric
  on every bulb it pairs; a vendor's app would leave its own) — said in the
  step, idempotent. `pair --only-fabric` does the same once, at adoption
- a Matter node that reports **no serial number** (a Govee H6008 does not)
  is keyed on the hardware address its diagnostics report: the row carries
  `mac`, `apply` finds the device through the node's diagnostics
- **fx: a run never started** — the snapshot scene was named with
  `context.id`, and a script's variables know `this` but no `context`
  (found on the first bulb: *'context' is undefined*); named by the clock
  now (`now().strftime(...)`), one scene per run as before
- the Zigbee walk (`pair --room` alone, `suggest`), `backup`, `restore`,
  `doctor` move to 0.6

## 0.4.1 — effects that feel natural (2026-08-30)

Tom, on 0.4.0's strike: *"2 secs for a stroke is really a lot … random
times and light, not too much random, it should keep a stroke logic … a
glitch effect like a glitching neon … push to the limits of the ms."*

- **the `ha` backend's floor is 0.05 s**, not 0.2: Home Assistant's own
  engine honours a 50 ms delay and a `turn_on` returns once the integration
  has sent its message — the radio underneath is the real floor (the
  per-protocol envelopes, measured at the bench, take over when the
  compiler picks a backend per target). 0.4.0's 0.2 was a guess that
  stretched every stroke into a metronome
- **ranges in the shape language** — any number in a step may be `[lo, hi]`
  (a hold, a level, a transition, a repeat count), drawn at run time by the
  script inside those bounds (`range(60, 121) | random`, milliseconds for a
  time); the shape is the logic, the width of each range is the leash; a
  range whose low end sits under the floor is clamped at run time and said
  in `check` (*holds down to 0.04 s asked, the backend gives 0.05 → the low
  end stretched*)
- **`strike` rewritten as a stroke**: a leader flash (60–120 ms), a dark gap
  (40–100 ms), one to three after-flickers at 20–50 % (40–90 ms), the return
  stroke at 70–100 % (80–140 ms), a tail fading out over 0.3–0.8 s — ≈
  0.5–1.5 s in all, two runs never the same
- **new bricks**: `lightning` (a storm — 3 to 6 strikes with 2–9 s of dark
  between), `flicker` (random short on/off at random levels — a faulty
  contact), `glitch` (a glitching neon — bursts of flicker, dark between),
  `neon` (a neon starting up: stutters, then on — `restore: false`), `fire`
  (a flame — warm levels wandering 40–90 % with 100–300 ms ramps, one
  message per step: a budget question on Zigbee, a program elsewhere later)
- none of it has run on a light yet: the bench at the walk writes the real
  floors into the envelopes

## 0.4.0 — the skeleton: the vocabulary by role (2026-08-30)

The house's standard library, buildable before a single bulb exists — a
mode machine, signals, scenes, effects and stories rendered on a brain with
zero lights, filled by the walk later. Five words, one pack each; one file
holds one thing.

- **`role`** on a thing's row — what it is FOR in its room (`main`, `accent`,
  `lamp`, `strip`, `night`, `shelf`, `console`, `screen`, `speaker`,
  `satellite`, `motion`, `door`…; open, like `kind`) — and **`at`**, its place
  in the role's layout (`front_left`, `row_3`); a role couples a scene to a
  purpose, not to a device, so the room files are written now and survive a
  bulb's replacement. A room declares its roles (`roles:` — a label, a
  `layout` for a ceiling of many lights); a role nothing fills renders
  nothing and `check` lists it as a hint, never an error
- **`aliases`** on areas and things — what people say; the conductor pushes
  them to Home Assistant's area aliases beside the id, and **adopts an area
  by alias**: a room whose id changes (`salon` → `living_room`) keeps its
  Home Assistant area and its things, nothing is duplicated
- **`include:`** — an engine feature: `rooms: rooms/*.yml` (one file per
  room, merged into the area of the same id or appended), `modes: modes.yml`,
  `fx: fx.yml`, `scenarios: scenarios/*.yml` (one story per file), relative
  to home.yml; each file validated on its own first so a fault names the
  file; a literal path must exist, a glob may match nothing
- **pack `signals`** — `sensor.house_period` (the last period boundary
  passed today, from **four times the family edits in the UI**:
  `input_datetime.house_period_<period>`, re-read every minute),
  `sensor.daylight` (`dark · dim · bright` from the sun's elevation, the
  thresholds in modes.yml), `binary_sensor.night`, `house_occupied` (off in
  a mode that says `away: true`), `house_quiet` (a mode that says `quiet:
  true`), `<room>_occupied` wherever a room has a motion thing — a signal
  that cannot be measured is absent, never "off"
- **pack `modes`** — `input_select.house_mode` from modes.yml, one automation
  per transition (the mode → every room → its scene: the mode's `scene`,
  `default`, `off`, the room's own line, or `else`), the **clock rules** (a
  period's beginning moves the mode, only from the modes named), the
  **defaults that follow** (a lit room takes its new default when the period
  or the daylight changes, in a mode whose scene is `default`); the house
  card on the phone: the mode, the period, the daylight, the four times
- **pack `scenes`** — `script.<room>_<scene>` per scene by role once a role
  it names is filled (`brightness`, `ct: warm|neutral|cool|<kelvin>`,
  `color: #rrggbb`, `transition`; a light role aims at its group
  `light.<room>_<role>`, a switch role at its things), `off` implicit (every
  filled light or switch role off — a screen or a speaker goes off only when
  a scene names it),
  `script.<room>_default` + `sensor.<room>_default` = the scene "on" means
  now, per period × daylight (`defaults:` in the room file)
- **pack `fx`** — `shapes/` are the bricks (`flash · fade · pulse · blackout ·
  strike`, composed with `use:`; a step says `$field` to read the script's
  field at run time), `backends/` the compilers with their **envelope**
  (`ha` compiles: the generic light-service loop, its 0.2 s step a floor to
  measure; `zigbee`, `wled`, `yeelight`, `matter` carry their numbers, read
  at the source, and no compiler yet); `script.fx_<shape>` with `target` +
  the shape's fields — snapshot (`scene.create`), the steps, the snapshot
  back (`scene.turn_on` + `scene.delete`); every hold under the backend's
  step is stretched **and said** in `check`, a runtime hold clamped
- **pack `notify`** — the mouth: `script.tell` (message, title, severity —
  a persistent notification always, the phones unless `house_quiet` is on or
  the severity is alarm); `notify.household` and `notify.<person>` from the
  people's **`phone:`** (the companion app's slug)
- **pack `scenarios`** — a story file (`steps:` of `mode` · `scene:
  room/scene` · `fx` · `wait` · `tell`) → `script.scenario_<id>`
- pack `lighting`: **one light group per role** (`light.<room>_<role>`) and
  per layout row (`light.<room>_<role>_<prefix>` once two of its places are
  filled), beside the room's
- the conductor: **the knobs** — the periods' times and the first mode are
  seeded ONCE per brain from the files, and the UI's value is read, compared
  and kept after (`knob house_period_morning: 07:00 — set from the UI (the
  file says 06:30), kept`); the conductor keeps its own memory of the seed
  (`<root>/.regie/knobs.json`) because a fresh helper does not read
  `unknown` — a time helper starts at 00:00, a select at its first option
  (found live: four boundaries at 00:00 made the period `night` and the
  clock rule moved the house to night); the engine renders no `initial:` on
  a helper, which would reset it at every restart
- `check` reports the vocabulary: the modes, the periods, the clock, each
  room's roles (filled / waiting), its scenes and the scripts they render,
  the fx backend and every stretch, the stories, the files included — and
  `hints:` beside `warnings:` (`--strict` fails on warnings only)
- the witness house grows: room files, modes.yml, fx.yml, a story, roles on
  its things, a 12-place ceiling; rendered, then `check_config` in Home
  Assistant 2026.8.3 clean
- read at the source while building: a script field's selector is written
  bare (`text:`), `text: {}` is refused; YAML 1.1 reads a bare `off` as
  false — the schema takes both; `input_datetime`'s `initial` overrides the
  restored value at every start
- the walk, `backup` / `restore` / `doctor` move to 0.5

## 0.3.5 (2026-08-30)

- a test's expectation corrected (a second row of a single-entry domain is
  served by the first's entry: `ok`, not `changed`) — 0.3.4 shipped with it red
  because a `pytest | tail` pipeline reports `tail`'s status; the release
  chain reads pytest's own now

## 0.3.4 — a box that is several things (2026-08-30)

- **`integration:` takes a list** — one config entry per domain named: a
  receiver is `[heos, denonavr]` (the music view and the amplifier's own
  inputs, sound modes, zones), a TV `[androidtv_remote, cast]` (the remote
  and the screen things are sent to); the step lines read `entry <thing>
  (<domain>)`; `regie link <thing>` walks every domain of the row that has
  no entry yet and skips the ones that do

## 0.3.3 — the brain's own door for a consent (2026-08-30)

- **`house.my: false`** — Home Assistant's oauth2 helper sends every consent
  through `my.home-assistant.io` whenever the `my` integration is loaded, and
  `default_config` has no "minus one"; a house that wants its own door as the
  callback (`<url>/auth/external/callback`, what a vendor's app registers)
  renders `default_config`'s members written out without `my` (the list the
  product pins in `base.yml`, read from the manifest at the tested version)
- the client sends **`HA-Frontend-Base: <house url>`** — the header the
  frontend sends and the one Home Assistant builds that callback from when
  `my` is absent (`regie link` answered "No header in request" without it)

## 0.3.2 (2026-08-30)

- the `no-environment` gate's hatch on Home Assistant's own local backup
  agent id (a real value by nature) was lost in 0.3.0's rewrite of `apply.py`,
  then landed on the wrong line under the formatter in 0.3.1: CI red twice for
  a name that names nobody — the hatch sits on the value's own line now, and
  the gate runs after the formatter

## 0.3.0 — the things' integrations (2026-08-30)

A row that names an `integration:` becomes a config entry:

- **`regie apply`** walks one config flow per such row (`src/regie/flows.py`,
  the walker the MQTT entry now rides too): the flow started as a user
  would — or a discovered one continued when it is certainly this thing's
  (its unique id is the row's mac, or the domain's only one for the house's
  only row) — each form filled from the row (`host`, `mac`, the label) and
  the form's own defaults. **Keyed on the domain**: the API shows an
  entry's domain and title, never its address or unique id, so a domain's
  entries satisfy its rows in order and the integration's own unique id
  keeps a thing from being set up twice. Two new step states beside
  ok/changed: **`waiting`** (the thing did not answer — off, or not at that
  address yet; the flow is closed and tried again at the next apply, the
  converge does not fail) and **`by hand`** (a person is needed). What
  needs a person is read from the brain, never from a table of ours: the
  domains that take application credentials (`application_credentials/config`
  — a consent in a browser) and the forms with a `pin`/`pairing_code`
  field (the domain's own translations — a PIN read off a screen). Such a
  flow is never started by a converge: nothing makes a screen show a PIN
  to nobody. The step line carries the domain's `iot_class` when it is a
  cloud one: the dossier can say what stops without the internet
- **application credentials** created from the secrets `<domain>_client_id`
  + `<domain>_client_secret` for the OAuth domains the rows name, keyed on
  the domain and the client id
- **`regie link home.yml <thing>`** — the same walker with a person at
  hand: the PIN typed from the screen, the consent's address printed for a
  browser and the brain's callback awaited (`data_entry_flow_progressed`),
  then the entry
- the walk (`pair`, `suggest`) and `backup`/`restore`/`doctor` move to 0.4
- the rendered files no longer carry the engine's version in their header (the
  render manifest does): an engine bump whose templates did not change rewrites
  nothing and restarts nothing — found live at the first 0.3 converge (10 files
  rewritten, both services restarted, for a header)

## 0.2.0 — the brain (2026-08-29)

The brain runs, and what only its API can set is set from the file:

- **`regie up`** — the rendered brain on this host (profile `ct`): units
  placed under systemd, images pulled when absent, a service restarted when
  its unit or its rendered files changed since the last `up`, started when
  it is not running, a unit the house no longer renders stopped and
  removed; the pinned custom components the house asks for fetched and
  verified by digest (`auth_oidc` v1.2.1 for the OIDC door); `--check`
  prints the plan
- **`regie apply`** — the conductor, first release: the first boot (the
  owner account from `owner:`, the core config, analytics off), the
  long-lived tokens the house names (`tokens:`, root-only under
  `<root>/.regie/tokens/`; the conductor's own re-minted by the owner's
  password if lost), floors and areas (keyed on the house's id kept as an
  alias), the MQTT integration, the backup schedule (`backup:`, encrypted);
  `--check` prints the plan. Two new secrets: `owner_password`,
  `backup_password`
- **the sketchpad is closed** — `automations.yaml`, `scenes.yaml`,
  `scripts.yaml` are rendered empty at every render: automations are
  packages (read-only in the UI by Home Assistant's own rule); a draft saved
  in the UI works until the next render
- **the schema** gains `owner`, `backup`, `tokens`, `floors`,
  `paths.units_dir`, and `oidc.features` / `oidc.claims` passed to the
  component as is
- **role `brain`** built: the house handed over, `check` → `render` → `up`
  → `apply`, secrets through the environment, `changed` read from the
  engine's own counts; `render --out` defaults to the house's root
- `backup` / `restore` / `doctor` move to 0.3


## 0.1.0 — the seams (2026-08-29)

The first release fixes the shape, so what comes later is added and never
rewritten:

- **the schema** (`schema: 1`) — a house is `home.yml`: areas, people,
  things (`kind` and `via` are open vocabularies), the radios, the door;
  the packs' fragments are merged before validation
- **the engine** — `check` (validate, cross-check, the plan), `render` (the
  units and the config tree, marked so a later render prunes what the house
  no longer names), `mint` and `init`; `up`, `apply`, `backup`, `restore`,
  `doctor` (0.2) and `pair`, `suggest` (0.3) declared, each naming its release
- **profile `ct`** — a Debian-like host with podman + systemd: Quadlet units on
  host networking, one root; tested against Home Assistant 2026.8.3,
  Mosquitto 2.0.22, Zigbee2MQTT 2.13.0
- **pack `lighting`** — a light group per room, motion lights, "a thing went
  silent", the phone's room cards; a house's own packs load the same way
- **the witness house** (`examples/maison-temoin`) — five rooms, one thing
  of every kind, rendered on every commit
- **the collection `tomblancdev.regie`** — the fleet driver: role `engine`
  (the CLI on a host, from this tag); role `brain` as a contract for 0.2
- the image (`ghcr.io/tomblancdev/regie`), the family mark, MIT
