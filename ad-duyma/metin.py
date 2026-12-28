"""Egitim sozlerini yazar: ad, ada benzeyen sozler, siradan konusma. Kullanim: metin.py <cikti.json>"""
import json, random, sys
R = random.Random(7)
EGITIM = ['F1', 'F2', 'F3', 'F4', 'M1', 'M2', 'M3', 'M4']          # F5 ve M5 yalniz sinavda
SINAV = ['F5', 'M5']
AD = ['Misola.', 'Misola,', 'Misola!', 'Misola?', 'Misola...', 'Misola']
YAKIN = dict(
    tr='mesela|misal|misal olarak|misafir|misafirler|mısırla|mısır|masala|masal|mesele|musalla|müsaade|misina|misket|mis kokulu|nisan|Nisa ile|bisküvi|pusula|pisi|mimoza|isot|mis hava|bu masada|kim söyler|hemen sola|sola dön|biraz sola|bir mola|bisiklet|miskin|misyon|mısra|mizah|mezura|mis sabun|bize sor|bizi sorma|benim solum|misafire söyle|Musa ile|Melisa|Melisa ile|Lisa ile|çisil|şişe|vizyon|missin sen|kola|pikola|bir kola|okula|yola|mola verelim',
    en='missile|missiles|miss it all|miso soup|me so|my sofa|my sole|mister|missed a lot|mix a lot|me and Lola|pistol|Missouri|mosaic|medical|musical|miss all|resolve|parasol|console|insole|vista|the sofa|me solo|solar|missing a lot|this whole|is Ola here|granola|gondola|Coca-Cola|mezzo|visual|nicely|minus all|middle|a mission',
    de='Müsli|Mieser|mir so|mit so|Insel|Musik|Mission|Museum|die Sohle|meine Sohle|Konsole|isoliert|Pistole|Mosel|Rizola|Nikola|wieso|wieso lange|Gondel|Cola|miesepetrig|mies gelaunt|im Sommer|mitsingen|bitte so|Himmel|Missgeschick|Wiese|die Rose da|Misere',
    es='mesa|mi casa|mi sobrina|mi solución|misa|misión|música|me solía|musical|pistola|mi suelo|consola|amapola|mi sopa|visita|me solo|miserable|mi sombra|bolsa|isla|mi salsa|mi hola|me asoma|gaseosa|mi escuela|camisa|camisas|misterio|mi sonrisa|cola',
    fr='mise en place|mission|mésange|mi-août|mes amis|isole|console|musée|musique|ma sole|boussole|mes eaux|misère|miss|mistral|le sol|du sol|mise à|mes soldes|il isole|miroir|limousine|gondole|mis au|désolé|mimosa|mes livres|le soleil|la mise|bémol')
HECE = [(a + b + c).capitalize() for a in ('mi', 'ni', 'bi', 'li', 'ma', 'mu', 'mo', 'me', 'si', 'ki') for b in ('so', 'sa', 'ko', 'to', 'no', 'ro', 'do', 'mo') for c in ('la', 'ra', 'na', 'ma', 'ta', 'ka', 'li', 'lu')]
HECE = [h for h in HECE if h not in ('Misola', 'Nisola', 'Misala', 'Bisola', 'Lisola', 'Mesola', 'Masola', 'Misoli', 'Misolu', 'Misora', 'Kisola', 'Sisola', 'Musola', 'Mosola')]
KEL = dict(
    tr='ben sen biz onlar bugün yarın dün akşam sabah öğlen gece hafta ay yıl saat dakika ev okul iş yol araba otobüs tren uçak telefon bilgisayar ekran masa sandalye kapı pencere bahçe ağaç çiçek su çay kahve ekmek peynir zeytin yumurta süt elma armut portakal domates biber soğan pilav çorba salata tatlı tuzlu sıcak soğuk büyük küçük yeni eski güzel kötü hızlı yavaş uzun kısa kolay zor gelmek gitmek almak vermek bakmak görmek duymak yazmak okumak çalışmak uyumak yürümek koşmak konuşmak dinlemek sormak söylemek beklemek anlamak bilmek istemek sevmek geldi gitti aldı verdi baktı gördü yazdı okudu çalıştı uyudu konuştu dinledi sordu söyledi bekledi anladı istiyor yapıyor geliyor gidiyor olacak olmuş belki tamam hayır evet ama çünkü sonra önce şimdi hemen burada orada nerede nasıl neden kim hangi kaç anne baba kardeş arkadaş çocuk doktor öğretmen komşu müzik film kitap oyun para fatura toplantı randevu market pazar eczane hastane deniz dağ yağmur kar güneş rüzgar mavi yeşil kırmızı beyaz siyah sarı bir iki üç dört beş altı yedi sekiz dokuz on yirmi elli yüz bin salı çarşamba perşembe cuma sola sağa düz ileri geri mutfak salon oda banyo',
    en='the a my your our today tomorrow yesterday morning evening night week month hour minute house school work road car bus train plane phone computer screen table chair door window garden tree flower water tea coffee bread cheese egg milk apple orange tomato pepper onion rice soup salad sweet hot cold big small new old good bad fast slow long short easy hard come go take give look see hear write read sleep walk run talk listen ask say wait know want love came went took gave looked wrote slept said maybe yes no but because then before now here there where how why who which mother father brother friend child doctor teacher neighbor music movie book game money bill meeting market hospital sea mountain rain snow sun wind blue green red white black yellow one two three four five six seven eight nine ten twenty hundred kitchen room also really should could would never always something nothing',
    de='der die das mein dein unser heute morgen gestern abend nacht woche monat stunde minute haus schule arbeit straße auto bus zug flugzeug telefon rechner bildschirm tisch stuhl tür fenster garten baum blume wasser tee kaffee brot käse ei milch apfel tomate zwiebel reis suppe salat süß heiß kalt groß klein neu alt gut schlecht schnell langsam lang kurz leicht schwer kommen gehen nehmen geben sehen hören schreiben lesen schlafen laufen sprechen fragen sagen warten wissen lieben kam ging nahm sagte vielleicht ja nein aber weil dann vorher jetzt hier dort wo wie warum wer mutter vater bruder freund kind arzt lehrer nachbar musik film buch spiel geld rechnung markt meer berg regen schnee sonne wind blau grün rot weiß schwarz eins zwei drei vier fünf sechs sieben acht neun zehn küche zimmer auch wirklich immer nie etwas nichts',
    es='el la mi tu nuestro hoy mañana ayer tarde noche semana mes hora minuto casa escuela trabajo calle coche autobús tren avión teléfono ordenador pantalla mesa silla puerta ventana jardín árbol flor agua té café pan queso huevo leche manzana naranja tomate cebolla arroz sopa ensalada dulce caliente frío grande pequeño nuevo viejo bueno malo rápido lento largo corto fácil difícil venir ir tomar dar mirar ver oír escribir leer dormir caminar correr hablar preguntar decir esperar saber querer vino fue dijo quizás sí no pero porque luego antes ahora aquí allí dónde cómo quién madre padre hermano amigo niño médico profesor vecino música película libro juego dinero factura reunión mercado mar montaña lluvia nieve sol viento azul verde rojo blanco negro uno dos tres cuatro cinco seis siete ocho nueve diez cocina también siempre nunca algo nada',
    fr="le la mon ton notre aujourd'hui demain hier soir matin nuit semaine mois heure minute maison école travail route voiture bus train avion téléphone ordinateur écran table chaise porte fenêtre jardin arbre fleur eau thé café pain fromage oeuf lait pomme orange tomate oignon riz soupe salade sucré chaud froid grand petit nouveau vieux bon mauvais rapide lent long court facile difficile venir aller prendre donner regarder voir entendre écrire lire dormir marcher courir parler demander dire attendre savoir vouloir peut-être oui non mais parce que puis avant maintenant ici là où comment pourquoi qui mère père frère ami enfant médecin professeur voisin musique film livre jeu argent facture réunion marché mer montagne pluie neige soleil vent bleu vert rouge blanc noir un deux trois quatre cinq six sept huit neuf dix cuisine aussi toujours jamais quelque chose rien")
KEL = {d: v.split() for d, v in KEL.items()}; YAKIN = {d: v.split('|') for d, v in YAKIN.items()}; DIL = ['tr', 'tr', 'en', 'de', 'es', 'fr']
def karisim(l):
    if R.random() < .25: return {R.choice(l): 1.0}
    s = R.sample(l, min(len(l), R.choice([2, 2, 3]))); w = [R.random() + .1 for _ in s]; return {v: round(x / sum(w), 3) for v, x in zip(s, w)}
def cumle(d, n): return (' '.join(R.choice(KEL[d]) for _ in range(n)) + R.choice(['.', '.', '?', '!'])).capitalize()
o = []
def ekle(k, t, c, d, v, a=.8, b=1.3): o.append(dict(k=k, t=t, c=c, d=d, v=v, h=round(R.uniform(a, b), 2), s=len(o)))
if sys.argv[2:] == ['cok-yakin']:                        # dorduncu liste: sinavda adi andirdigi gorulen soz obekleri
    CY = dict(tr='misal olarak|misal olsun|misal olur|bir misal olarak|misali olan|misal onlar|mesela o|mesela olur|mesela onlar|mesela olarak|masal olarak|masal olur|masalı olan|misafir olarak|misafir olur|mısır olarak|müsait olan|müsait olursan|mis o koku|temsil olarak|asıl olan|nasıl olacak|nasıl olur|hasıl olan|misilleme',
        en='missile landed|missiles launched|me so long|miss a lot|miss a long one|my soul is|me solar panel|missed Olga|mix all of it|this so loud',
        de='mir so lange|mir ist so langweilig|mit so langen|ich miss so lange|wie so lange|mies oder|mir so laut|mit Sohle|bis so lange', es='mi suela está|mis olas|mi solar|mi zona|misa larga|mis horas|mi sello|mi sal|mi salón', fr="mise au lavage|mais isole|tournesol a|mes amis sont là|mise au lit|mis au lait|le sol a|mise en vente|il isole un")
    o = []; R.seed(13)
    for i in range(620): d = 'tr' if i % 2 else ['en', 'de', 'es', 'fr'][(i // 2) % 4]; y = R.choice(CY[d].split('|')); ekle('egitim', 'yakin', [y + '.', y + ' ' + cumle(d, 3).lower(), cumle(d, 1)[:-1] + ' ' + y + ' ' + cumle(d, 1).lower()][i % 3], d, karisim(EGITIM), .82, 1.25)
    for x in o: x['s'] += 30000
    json.dump(o, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False); print(len(o)); sys.exit()
if sys.argv[2:] == ['yavas']:                            # ucuncu liste: hizli soyleyiste kisa soz bozuldugu icin yavas soylenmis adlar
    o = []; R.seed(11)
    for i in range(900): ekle('egitim', 'ad', AD[i % 6], DIL[i % 6 if i % 7 else 0], karisim(EGITIM), .78, 1.06)
    for x in o: x['s'] += 20000
    json.dump(o, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False); print(len(o)); sys.exit()
if len(sys.argv) > 2:                                  # ikinci liste: ad cumlenin basinda, ada benzeyen soz cumlenin icinde
    o = []
    for i in range(1100): d = DIL[i % 6]; ekle('egitim', 'ad', R.choice(['Misola, ', 'Misola, ', 'Misola ', 'Misola! ']) + cumle(d, R.randint(2, 4)).lower(), d, karisim(EGITIM), .85, 1.3)
    for i in range(400): d = DIL[i % 6]; ekle('egitim', 'yakin', cumle(d, 1)[:-1] + ' ' + R.choice(YAKIN[d]) + ' ' + cumle(d, 2).lower(), d, karisim(EGITIM), .85, 1.3)
    for x in o: x['s'] += 10000
    R.shuffle(o); json.dump(o, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False); print(len(o)); sys.exit()
for i in range(2600): ekle('egitim', 'ad', AD[i % 6], DIL[i % 6 if i % 7 else 0], karisim(EGITIM))
for i in range(1500): d = DIL[i % 6]; y = R.choice(YAKIN[d]); ekle('egitim', 'yakin', y + '.' if i % 2 else y + ' ' + cumle(d, 3), d, karisim(EGITIM))
for i in range(500): ekle('egitim', 'yakin', R.choice(HECE) + R.choice(['.', ',', '!']), DIL[i % 6], karisim(EGITIM))
for i in range(900): d = DIL[i % 6]; ekle('egitim', 'gunluk', cumle(d, R.randint(7, 12)), d, karisim(EGITIM), .9, 1.25)
for i in range(180): ekle('sinav', 'ad', AD[i % 3], ['tr', 'en', 'de', 'es', 'fr'][i % 5], karisim(SINAV))
for d in YAKIN:
    for y in YAKIN[d][:20]: ekle('sinav', 'yakin', y + '.', d, {R.choice(SINAV): 1.0})
for i in range(150): d = DIL[i % 6]; ekle('sinav', 'gunluk', cumle(d, 10), d, karisim(SINAV), .95, 1.15)
R.shuffle(o); json.dump(o, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter; print(len(o), Counter((x['k'], x['t']) for x in o))
