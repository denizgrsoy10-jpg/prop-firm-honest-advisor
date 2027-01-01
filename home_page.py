"""
home_page.py
------------
The last page of a report: one sheet for somebody who has never traded.

The file fills in what a file knows. What no file can know (borrowed money, other accounts) gets a
line to write on, by hand: we do not ask for it and never see it. The lower part is a note to cut
off, with a limit that two people sign.

own() and challenge() say what stands on the page. sheet() prints the page alone, and pdf_export
puts the same page at the end of the report.
"""

from __future__ import annotations
import io
import os
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Flowable, PageBreak, Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
MAGNET = os.path.join(HERE, "assets", "candor-magnet.png")
HELP = "gamblingtherapy.org"
GREEN, LIGHT, GOLD, BRICK = "#00774C", "#7DC2A4", "#FFCC00", "#C21821"
MANY = 50                     # from here on "about so many attempts" says nothing any more

LANGS = {"en": "English", "es": "Español", "pt": "Português", "fr": "Français", "de": "Deutsch",
         "tr": "Türkçe", "id": "Bahasa Indonesia"}

# money: where the sign stands, and what parts the thousands. day: how a date is written.
SHAPE = {"en": ("{s}{n}", ",", "{d} {m} {y}"), "es": ("{n} {s}", ".", "{d} de {m} de {y}"),
         "pt": ("{s} {n}", ".", "{d} de {m} de {y}"), "fr": ("{n} {s}", "\u00a0", "{d} {m} {y}"),
         "de": ("{n} {s}", ".", "{d}. {m} {y}"), "tr": ("{s}{n}", ".", "{d} {m} {y}"),
         "id": ("{s}{n}", ".", "{d} {m} {y}")}
DOLLAR = {"es": "US$", "pt": "US$", "fr": "$US", "id": "US$"}
MONTHS = {
    "en": "January February March April May June July August September October November December",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro",
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "tr": "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık",
    "id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember"}

WORDS = {
    "en": dict(
        title="For the person at home",
        lead="This page is about a trading account. The numbers come from the account's own history file, not from anybody's memory. You don't need to know anything about trading to read it.",
        says="What the file says", put="Money that went in", out="Money that came back out",
        left="In the account on {date}", lost="Lost so far", won="Made so far",
        fees="Fees paid to the broker, counted above", worst="Lost on the worst single day, {date}",
        weeks="Weeks that ended with less money", of="{a} of {b}",
        runs="If it goes on exactly like this, the money runs out around {date}. That is the account's own days played forward, not a forecast.",
        blind="The losses that could end this account are not in the file yet, so nobody can honestly put a date on it.",
        typed="The file does not show money going in or out. The first amount was typed in by hand.",
        cannot="What no file can say", borrowed="How much of it was borrowed, and from whom",
        moved="Money added or taken out later", other="Other accounts", open="Trades still open today. They can still lose.",
        look="Look at the account together too, on your own screen. A file can be incomplete.",
        tonight="None of this has to be settled tonight.",
        help="If it has become more than money, there is free help in many languages, for both of you:",
        cut="Cut along the line. It fits on a fridge door.", limit="Our limit", sign="Signature",
        when="When the account reaches {blank} it is over.",
        rule="No new money goes in. We look at it together on the 1st of every month.",
        c_lead="A trading challenge is a test you pay for. Pass it, and you trade a company's money and keep part of the profit. Break one rule, and the fee is gone. These numbers come from {n} past trades, replayed thousands of times against this company's rules.",
        c_says="What 100 tries would bring", c_paid="Tries that end with money paid out",
        c_unpaid="Tries that pass but bring no payment", c_pass="Tries that pass", c_lost="Tries that end with the fee gone",
        c_name="The challenge", c_fee="One try costs", month="{x} a month", more="more than {x}",
        c_burn="Fees until one try passes, on average", c_first="Usual first payment",
        c_home="Put simply: of 100 tries, about {n} bring no money home.",
        c_range="The share that passes could be anywhere from {lo} to {hi} of 100. The file can't say it more exactly.",
        c_blind="The losses that would decide this are not in the file yet, so there is no honest number to give.",
        c_note="This is a calculation from past trades, not a promise. Real odds are likely to be lower, because the file does not show what happened inside a day.",
        c_spent="Spent on challenges before this one", c_source="Where the money for the fee comes from",
        c_when="We stop after {blank} tries, or when {blank} is spent.", c_rule="We decide about the next one together."),
    "es": dict(
        title="Para la persona que está en casa",
        lead="Esta página trata de una cuenta de trading. Los números salen del historial de la propia cuenta, no de la memoria de nadie. No hace falta saber nada de trading para leerla.",
        says="Lo que dice el archivo", put="Dinero que entró", out="Dinero que volvió a salir",
        left="En la cuenta el {date}", lost="Perdido hasta ahora", won="Ganado hasta ahora",
        fees="Comisiones pagadas al bróker, ya contadas arriba", worst="Perdido en el peor día, {date}",
        weeks="Semanas que acabaron con menos dinero", of="{a} de {b}",
        runs="Si todo sigue exactamente igual, el dinero se acaba hacia el {date}. Son los propios días de la cuenta llevados hacia delante, no un pronóstico.",
        blind="Las pérdidas que podrían acabar con esta cuenta todavía no están en el archivo, así que nadie puede ponerle una fecha honesta.",
        typed="El archivo no muestra dinero que entra o sale. La primera cantidad se escribió a mano.",
        cannot="Lo que ningún archivo puede decir", borrowed="Cuánto era prestado, y de quién",
        moved="Dinero añadido o retirado después", other="Otras cuentas", open="Operaciones abiertas hoy. Todavía pueden perder.",
        look="Conviene mirar también la cuenta misma, juntos y en tu pantalla. Un archivo puede estar incompleto.",
        tonight="Nada de esto tiene que resolverse esta noche.",
        help="Si ya es algo más que dinero, hay ayuda gratuita en muchos idiomas, para los dos:",
        cut="Para cortar por la línea. Cabe en la puerta de la nevera.", limit="Nuestro límite", sign="Firma",
        when="Si la cuenta baja a {blank}, se acabó.",
        rule="No entra más dinero. La miramos juntos el día 1 de cada mes.",
        c_lead="Un challenge de trading es una prueba de pago. Quien la supera opera con el dinero de una empresa y se queda con una parte de las ganancias. Quien rompe una regla pierde la cuota. Estos números salen de {n} operaciones pasadas, repetidas miles de veces con las reglas de esta empresa.",
        c_says="Lo que darían 100 intentos", c_paid="Intentos que acaban con un pago",
        c_unpaid="Intentos superados que no traen ningún pago", c_pass="Intentos superados", c_lost="Intentos en los que se pierde la cuota",
        c_name="El challenge", c_fee="Cada intento cuesta", month="{x} al mes", more="más de {x}",
        c_burn="Cuotas hasta superar uno, de media", c_first="Primer pago habitual",
        c_home="En pocas palabras: de cada 100 intentos, unos {n} no traen dinero a casa.",
        c_range="Los intentos superados podrían ser entre {lo} y {hi} de cada 100. El archivo no permite decirlo con más exactitud.",
        c_blind="Las pérdidas que decidirían esto todavía no están en el archivo, así que no hay un número honesto que dar.",
        c_note="Es un cálculo a partir de operaciones pasadas, no una promesa. Lo normal es que las probabilidades reales sean menores, porque el archivo no muestra lo que pasó dentro de cada día.",
        c_spent="Gastado antes en otros challenges", c_source="De dónde sale el dinero de la cuota",
        c_when="Paramos después de {blank} intentos, o cuando se hayan gastado {blank}.", c_rule="El siguiente lo decidimos juntos."),
    "pt": dict(
        title="Para quem está em casa",
        lead="Esta página é sobre uma conta de trading. Os números vêm do histórico da própria conta, não da memória de ninguém. Não é preciso entender de trading para ler.",
        says="O que o arquivo diz", put="Dinheiro que entrou", out="Dinheiro que voltou",
        left="Na conta em {date}", lost="Perdido até agora", won="Ganho até agora",
        fees="Taxas pagas à corretora, já contadas acima", worst="Perdido no pior dia, {date}",
        weeks="Semanas que terminaram com menos dinheiro", of="{a} de {b}",
        runs="Se tudo continuar exatamente assim, o dinheiro acaba por volta de {date}. São os próprios dias da conta levados adiante, não uma previsão.",
        blind="As perdas que poderiam acabar com esta conta ainda não estão no arquivo, então ninguém pode dar uma data honesta.",
        typed="O arquivo não mostra dinheiro entrando ou saindo. O primeiro valor foi digitado à mão.",
        cannot="O que nenhum arquivo pode dizer", borrowed="Quanto era emprestado, e de quem",
        moved="Dinheiro colocado ou retirado depois", other="Outras contas", open="Operações ainda abertas hoje. Elas ainda podem perder.",
        look="Vale olhar também a própria conta, juntos e na sua tela. Um arquivo pode estar incompleto.",
        tonight="Nada disso precisa ser resolvido hoje à noite.",
        help="Se já virou mais do que dinheiro, há ajuda gratuita em muitos idiomas, para vocês dois:",
        cut="Para recortar na linha. Cabe na porta da geladeira.", limit="Nosso limite", sign="Assinatura",
        when="Se a conta cair para {blank}, acabou.",
        rule="Não entra mais dinheiro. A gente olha junto todo dia 1º.",
        c_lead="Um challenge de trading é um teste pago. Quem passa opera o dinheiro de uma empresa e fica com uma parte do lucro. Quem quebra uma regra perde a taxa. Estes números vêm de {n} operações passadas, repetidas milhares de vezes com as regras desta empresa.",
        c_says="O que 100 tentativas trariam", c_paid="Tentativas que terminam em pagamento",
        c_unpaid="Tentativas que passam, mas não trazem pagamento", c_pass="Tentativas que passam", c_lost="Tentativas em que a taxa se perde",
        c_name="O challenge", c_fee="Cada tentativa custa", month="{x} por mês", more="mais de {x}",
        c_burn="Taxas até passar uma vez, em média", c_first="Primeiro pagamento típico",
        c_home="Em poucas palavras: de cada 100 tentativas, cerca de {n} não trazem dinheiro para casa.",
        c_range="As tentativas que passam podem ser de {lo} a {hi} em cada 100. O arquivo não permite dizer com mais exatidão.",
        c_blind="As perdas que decidiriam isso ainda não estão no arquivo, então não há um número honesto para dar.",
        c_note="É um cálculo a partir de operações passadas, não uma promessa. As chances reais devem ser menores, porque o arquivo não mostra o que aconteceu dentro de cada dia.",
        c_spent="Já gasto antes em outros challenges", c_source="De onde vem o dinheiro da taxa",
        c_when="Paramos depois de {blank} tentativas, ou quando {blank} forem gastos.", c_rule="O próximo a gente decide junto."),
    "fr": dict(
        title="Pour la personne à la maison",
        lead="Cette page parle d'un compte de trading. Les chiffres viennent de l'historique du compte lui-même, pas de la mémoire de quelqu'un. Il n'y a rien à savoir sur le trading pour la lire.",
        says="Ce que dit le fichier", put="Argent versé", out="Argent retiré",
        left="Sur le compte le {date}", lost="Perdu jusqu'ici", won="Gagné jusqu'ici",
        fees="Frais payés au courtier, déjà comptés plus haut", worst="Perdu le pire jour, le {date}",
        weeks="Semaines finies avec moins d'argent", of="{a} sur {b}",
        runs="Si tout continue exactement comme ça, il n'y aura plus d'argent vers le {date}. Ce sont les propres journées du compte, prolongées, pas une prévision.",
        blind="Les pertes qui pourraient vider ce compte ne sont pas encore dans le fichier. Personne ne peut donc donner une date honnête.",
        typed="Le fichier ne montre ni versements ni retraits. Le premier montant a été saisi à la main.",
        cannot="Ce qu'aucun fichier ne peut dire", borrowed="Combien était emprunté, et à qui",
        moved="Argent ajouté ou retiré ensuite", other="Autres comptes", open="Positions encore ouvertes. Elles peuvent perdre.",
        look="À regarder aussi ensemble : le compte lui-même, à l'écran. Un fichier peut être incomplet.",
        tonight="Rien de tout cela n'a besoin d'être réglé ce soir.",
        help="Si c'est devenu plus qu'une question d'argent, il y a de l'aide gratuite, en plusieurs langues, pour vous deux :",
        cut="À découper. Ça tient sur la porte du frigo.", limit="Notre limite", sign="Signature",
        when="Si le compte descend à {blank}, c'est fini.",
        rule="On ne remet pas d'argent. On le regarde ensemble le 1er de chaque mois.",
        c_lead="Un challenge de trading est un test payant. Si on le réussit, on trade l'argent d'une société et on garde une partie des gains. Si on enfreint une seule règle, les frais sont perdus. Ces chiffres viennent de {n} trades passés, rejoués des milliers de fois avec les règles de cette société.",
        c_says="Ce que donneraient 100 essais", c_paid="Essais qui finissent par un paiement",
        c_unpaid="Essais réussis, mais sans paiement", c_pass="Essais réussis", c_lost="Essais où les frais sont perdus",
        c_name="Le challenge", c_fee="Un essai coûte", month="{x} par mois", more="plus de {x}",
        c_burn="Frais jusqu'à une réussite, en moyenne", c_first="Premier paiement habituel",
        c_home="En clair : sur 100 essais, environ {n} ne rapportent rien à la maison.",
        c_range="Les essais réussis pourraient être entre {lo} et {hi} sur 100. Le fichier ne permet pas d'être plus précis.",
        c_blind="Les pertes qui décideraient de tout ne sont pas encore dans le fichier. Il n'y a donc pas de chiffre honnête à donner.",
        c_note="C'est un calcul à partir de trades passés, pas une promesse. Les vraies chances sont sans doute plus faibles, car le fichier ne montre pas ce qui s'est passé dans la journée.",
        c_spent="Déjà dépensé pour d'autres challenges", c_source="D'où vient l'argent des frais",
        c_when="On s'arrête après {blank} essais, ou quand {blank} sont dépensés.", c_rule="Le prochain, on le décide ensemble."),
    "de": dict(
        title="Für die Person zu Hause",
        lead="Auf dieser Seite geht es um ein Tradingkonto. Die Zahlen stammen aus der Historie des Kontos selbst, nicht aus dem Gedächtnis von jemandem. Man muss nichts über Trading wissen, um sie zu lesen.",
        says="Was die Datei sagt", put="Eingezahltes Geld", out="Wieder abgehobenes Geld",
        left="Auf dem Konto am {date}", lost="Bisher verloren", won="Bisher gewonnen",
        fees="Gebühren an den Broker, oben schon mitgezählt", worst="Am schlimmsten Tag verloren, {date}",
        weeks="Wochen, die mit weniger Geld endeten", of="{a} von {b}",
        runs="Wenn alles genau so weitergeht, ist das Geld um den {date} herum weg. Das sind die eigenen Tage des Kontos, weitergerechnet, keine Vorhersage.",
        blind="Die Verluste, die dieses Konto leeren könnten, stehen noch nicht in der Datei. Ein ehrliches Datum kann deshalb niemand nennen.",
        typed="Die Datei zeigt keine Ein- und Auszahlungen. Der erste Betrag wurde von Hand eingegeben.",
        cannot="Was keine Datei sagen kann", borrowed="Wie viel davon geliehen war, und von wem",
        moved="Später eingezahltes oder abgehobenes Geld", other="Andere Konten", open="Noch offene Trades. Sie können noch verlieren.",
        look="Seht euch auch das Konto selbst zusammen an, am Bildschirm. Eine Datei kann unvollständig sein.",
        tonight="Nichts davon muss heute Abend gelöst werden.",
        help="Wenn es um mehr als Geld geht, gibt es kostenlose Hilfe in vielen Sprachen, für euch beide:",
        cut="An der Linie abschneiden. Passt an die Kühlschranktür.", limit="Unsere Grenze", sign="Unterschrift",
        when="Fällt das Konto auf {blank}, ist Schluss.",
        rule="Neues Geld kommt nicht dazu. Am 1. jedes Monats sehen wir zusammen nach.",
        c_lead="Eine Trading-Challenge ist ein Test, für den man bezahlt. Wer besteht, handelt mit dem Geld einer Firma und behält einen Teil des Gewinns. Wer eine Regel bricht, verliert die Gebühr. Diese Zahlen stammen aus {n} vergangenen Trades, tausendfach mit den Regeln dieser Firma durchgespielt.",
        c_says="Was 100 Versuche bringen würden", c_paid="Versuche, die mit einer Auszahlung enden",
        c_unpaid="Bestanden, aber ohne Auszahlung", c_pass="Bestandene Versuche", c_lost="Versuche, bei denen die Gebühr weg ist",
        c_name="Die Challenge", c_fee="Ein Versuch kostet", month="{x} im Monat", more="mehr als {x}",
        c_burn="Gebühren bis zum ersten Bestehen, im Schnitt", c_first="Übliche erste Auszahlung",
        c_home="Kurz gesagt: Von 100 Versuchen bringen etwa {n} kein Geld nach Hause.",
        c_range="Bestehen könnten zwischen {lo} und {hi} von 100. Genauer kann es die Datei nicht sagen.",
        c_blind="Die Verluste, die das entscheiden würden, stehen noch nicht in der Datei. Eine ehrliche Zahl gibt es daher nicht.",
        c_note="Das ist eine Rechnung aus vergangenen Trades, kein Versprechen. Die echten Chancen sind wahrscheinlich kleiner, weil die Datei nicht zeigt, was innerhalb eines Tages passiert ist.",
        c_spent="Bisher für andere Challenges ausgegeben", c_source="Woher das Geld für die Gebühr kommt",
        c_when="Nach {blank} Versuchen ist Schluss, oder wenn {blank} ausgegeben sind.", c_rule="Über den nächsten entscheiden wir zusammen."),
    "tr": dict(
        title="Evdeki kişi için",
        lead="Bu sayfa bir trading hesabını anlatıyor. Rakamlar kimsenin hafızasından değil, hesabın kendi geçmiş dosyasından geliyor. Okumak için trading bilmek gerekmiyor.",
        says="Dosya ne diyor", put="Hesaba giren para", out="Geri çekilen para",
        left="{date} günü hesapta kalan", lost="Bugüne kadar kaybedilen", won="Bugüne kadar kazanılan",
        fees="Aracı kuruma ödenen masraf, yukarıdakine dahil", worst="En kötü günde kaybedilen, {date}",
        weeks="Daha az parayla biten haftalar", of="{b} haftada {a}",
        runs="Her şey aynen böyle giderse para {date} civarında biter. Bu bir tahmin değil, hesabın kendi günlerinin ileriye sarılmış hali.",
        blind="Bu hesabı bitirebilecek kayıplar henüz dosyada yok, bu yüzden kimse dürüst bir tarih veremez.",
        typed="Dosyada para giriş çıkışı yazmıyor. İlk tutar elle yazıldı.",
        cannot="Hiçbir dosyanın söyleyemeyeceği", borrowed="Ne kadarı borçtu, kime",
        moved="Sonradan eklenen ya da çekilen para", other="Başka hesaplar", open="Bugün hâlâ açık işlemler. Onlar da kaybedebilir.",
        look="Hesabın kendisine de birlikte, senin ekranından bakın. Dosya eksik olabilir.",
        tonight="Bunların hiçbiri bu gece çözülmek zorunda değil.",
        help="Mesele paradan büyüdüyse, ikiniz için de birçok dilde ücretsiz destek var:",
        cut="Çizgiden kes, buzdolabına as.", limit="Sınırımız", sign="İmza",
        when="Hesap {blank} seviyesine inerse bu iş biter.",
        rule="Üstüne yeni para konmaz. Her ayın 1'inde birlikte bakarız.",
        c_lead="Trading challenge, parayla girilen bir sınavdır. Geçen kişi bir şirketin parasıyla işlem yapar ve kârın bir kısmını alır. Tek bir kuralı bozan giriş ücretini kaybeder. Bu rakamlar geçmişteki {n} işlemden geliyor; hepsi bu şirketin kurallarıyla binlerce kez yeniden oynatıldı.",
        c_says="100 deneme ne getirirdi", c_paid="Sonunda para ödenen denemeler",
        c_unpaid="Geçen ama ödeme getirmeyen denemeler", c_pass="Geçen denemeler", c_lost="Ücretin yandığı denemeler",
        c_name="Challenge", c_fee="Bir denemenin ücreti", month="ayda {x}", more="{x} üstü",
        c_burn="Bir kez geçene kadar ortalama ücret", c_first="Genelde ilk ödeme",
        c_home="Kısacası: 100 denemenin yaklaşık {n} tanesi eve para getirmiyor.",
        c_range="Geçen deneme sayısı 100'de {lo} ile {hi} arasında olabilir. Dosya bundan daha kesin konuşamıyor.",
        c_blind="Sonucu belirleyecek kayıplar henüz dosyada yok, bu yüzden verilecek dürüst bir rakam da yok.",
        c_note="Bu, geçmiş işlemlerden yapılmış bir hesap, söz değil. Gerçek şans büyük ihtimalle daha düşük, çünkü dosya gün içinde ne olduğunu göstermiyor.",
        c_spent="Daha önce başka challenge'lara harcanan", c_source="Giriş ücreti hangi paradan çıkıyor",
        c_when="{blank} denemede ya da {blank} harcayınca dururuz.", c_rule="Bir sonrakine birlikte karar veririz."),
    "id": dict(
        title="Untuk orang di rumah",
        lead="Halaman ini tentang sebuah akun trading. Angkanya berasal dari riwayat akun itu sendiri, bukan dari ingatan siapa pun. Tidak perlu mengerti trading untuk membacanya.",
        says="Apa kata file ini", put="Uang yang masuk", out="Uang yang ditarik kembali",
        left="Sisa di akun pada {date}", lost="Hilang sejauh ini", won="Untung sejauh ini",
        fees="Biaya ke broker, sudah dihitung di atas", worst="Hilang di hari terburuk, {date}",
        weeks="Minggu yang berakhir dengan uang lebih sedikit", of="{a} dari {b}",
        runs="Kalau terus persis seperti ini, uangnya habis sekitar {date}. Ini hari-hari akun itu sendiri yang diteruskan ke depan, bukan ramalan.",
        blind="Kerugian yang bisa menghabiskan akun ini belum ada di file, jadi tidak ada yang bisa memberi tanggal dengan jujur.",
        typed="File ini tidak menunjukkan uang masuk atau keluar. Jumlah pertama diketik sendiri.",
        cannot="Yang tidak bisa dikatakan file mana pun", borrowed="Berapa yang pinjaman, dan dari siapa",
        moved="Uang yang ditambah atau ditarik kemudian", other="Akun lain", open="Transaksi yang masih terbuka. Masih bisa rugi.",
        look="Lihat juga akunnya bersama, di layarmu sendiri. File bisa saja tidak lengkap.",
        tonight="Semua ini tidak harus selesai malam ini.",
        help="Kalau ini sudah lebih dari soal uang, ada bantuan gratis dalam banyak bahasa, untuk kalian berdua:",
        cut="Gunting di garis ini. Pas untuk pintu kulkas.", limit="Batas kita", sign="Tanda tangan",
        when="Kalau akun turun sampai {blank}, selesai.",
        rule="Tidak ada uang baru yang masuk. Kita lihat bersama setiap tanggal 1.",
        c_lead="Challenge trading adalah ujian berbayar. Yang lulus memakai uang sebuah perusahaan dan mendapat sebagian keuntungannya. Yang melanggar satu aturan saja kehilangan biayanya. Angka ini berasal dari {n} transaksi yang sudah lewat, diputar ulang ribuan kali dengan aturan perusahaan ini.",
        c_says="Hasil dari 100 kali coba", c_paid="Percobaan yang berakhir dengan pembayaran",
        c_unpaid="Lulus, tapi tanpa pembayaran", c_pass="Percobaan yang lulus", c_lost="Percobaan yang biayanya hangus",
        c_name="Challenge", c_fee="Biaya sekali coba", month="{x} per bulan", more="lebih dari {x}",
        c_burn="Total biaya sampai sekali lulus, rata-rata", c_first="Pembayaran pertama yang biasa",
        c_home="Singkatnya: dari 100 percobaan, sekitar {n} tidak membawa uang ke rumah.",
        c_range="Yang lulus bisa antara {lo} sampai {hi} dari 100. File ini tidak bisa lebih tepat dari itu.",
        c_blind="Kerugian yang akan menentukan hasilnya belum ada di file, jadi tidak ada angka jujur yang bisa diberikan.",
        c_note="Ini hitungan dari transaksi yang sudah lewat, bukan janji. Peluang sebenarnya kemungkinan lebih kecil, karena file tidak menunjukkan apa yang terjadi di dalam satu hari.",
        c_spent="Yang sudah habis untuk challenge lain", c_source="Uang biayanya diambil dari mana",
        c_when="Kita berhenti setelah {blank} percobaan, atau kalau {blank} sudah terpakai.", c_rule="Yang berikutnya kita putuskan bersama."),
}


# ---------------------------------------------------------------------- how a language writes
def money(lang: str, x: float, cur: str = "$") -> str:
    form, sep, _ = SHAPE[lang]
    n = f"{abs(round(x)):,}"
    n = n.replace(",", "") if lang == "es" and abs(x) < 9999.5 else n.replace(",", sep)
    return form.format(n=n, s=DOLLAR.get(lang, "$") if cur == "$" else cur).replace(" ", "\u00a0")


def day(lang: str, d) -> str:
    n = "1er" if lang == "fr" and d.day == 1 else d.day
    return SHAPE[lang][2].format(d=n, m=MONTHS[lang].split()[d.month - 1], y=d.year)


# ------------------------------------------------------------------------- what stands on it
def balance(daily, meta: dict, start: float) -> tuple[float, float, float]:
    """Money in, money out and money left, as far as the file lists them."""
    put = float(start) + (meta.get("added_later") or 0.0)
    out = meta.get("taken_out") or 0.0
    return put, out, max(0.0, put - out + float(sum(daily)))


def own(daily, meta: dict, start: float, runs_out, lang: str, blind: bool = False) -> dict:
    """The trader's own account. Every line adds up: in = left + out + lost."""
    w = WORDS[lang]
    put, out, left = balance(daily, meta, start)
    gone = put - out - left
    last, worst, weeks = meta.get("last_day"), meta.get("worst_day"), meta.get("weeks")
    listed = meta.get("added_later") is not None
    total = max(put, left + out) or 1.0
    bar = [(max(0.0, left + min(0.0, gone)) / total, GREEN), (max(0.0, -gone) / total, LIGHT),
           (out / total, GOLD), (max(0.0, gone) / total, BRICK)]
    rows = [(None, w["put"], money(lang, put)), "bar",
            (GREEN, w["left"].format(date=day(lang, last)) if last else w["left"].split("{")[0].strip(), money(lang, left))]
    if out >= 0.5:
        rows.append((GOLD, w["out"], money(lang, out)))
    rows.append((BRICK, w["lost"], money(lang, gone)) if gone >= 0 else (LIGHT, w["won"], money(lang, gone)))
    rows.append("gap")
    if abs(meta.get("costs") or 0) >= 0.5:
        rows.append((None, w["fees"], money(lang, meta["costs"])))
    if worst:
        rows.append((None, w["worst"].format(date=day(lang, worst[0])), money(lang, worst[1])))
    if weeks:
        rows.append((None, w["weeks"], w["of"].format(a=weeks[0], b=weeks[1])))
    return {"lang": lang, "title": w["title"], "lead": w["lead"], "says": w["says"], "bar": bar, "rows": rows,
            "then": w["runs"].format(date=day(lang, runs_out)) if runs_out else w["blind"] if blind else None,
            "small": None if listed else w["typed"], "cannot": w["cannot"],
            "lines": [w["borrowed"]] + ([] if listed else [w["moved"]]) + [w["other"], w["open"]],
            "foot": [f"{w['look']} {w['tonight']}", w["help"]],
            "cut": w["cut"], "limit": w["limit"], "when": w["when"], "rule": w["rule"], "sign": w["sign"]}


def challenge(report: dict, firm: str, lang: str, public: bool = False) -> dict:
    """One challenge, before the fee is paid. The three shares add up to 100 tries."""
    w = WORDS[lang]
    x = next(r for r in report["firm_rows"] if r["firm"] == firm)
    pay = next((p for p in (report.get("payout") or {}).get("rows", []) if p["firm"] == firm), None)
    cur = "€" if "€" in x["fee_text"] else "$"
    fee = money(lang, x["fee"], cur)
    fee = ("~" if "(est.)" in x["fee_text"] else "") + fee
    fee = w["month"].format(x=fee) if "month" in x["fee_text"] else fee
    name = (x.get("public_label") or "") if public else x["firm"].replace(" — ", ", ")
    rows, squares, then, small = [], None, None, None
    passed = round(100 * x["pass_prob"])
    if x["verdict"] == "untested":                    # the history hides the losses that decide it
        then = w["c_blind"]
    else:
        paid = min(passed, round(100 * pay["both"])) if pay else passed
        squares = [(paid, GREEN), (passed - paid, GOLD), (100 - passed, BRICK)]
        rows = ["squares", (GREEN, w["c_paid"] if pay else w["c_pass"], str(paid))]
        if pay:
            rows.append((GOLD, w["c_unpaid"], str(passed - paid)))
            then = w["c_home"].format(n=100 - paid)
        rows += [(BRICK, w["c_lost"], str(100 - passed)), "gap"]
        small = w["c_range"].format(lo=round(100 * x["range_low"]), hi=round(100 * x["range_high"]))
    if public:                                        # only the sample on the website
        small = f"{small or ''} This page is a sample. The trades are invented.".strip()
    rows += [(None, w["c_name"], name), (None, w["c_fee"], fee)]
    if squares and x["fee_burn_total"]:
        few = x["pass_prob"] * MANY >= 1
        burn = money(lang, x["fee_burn_total"] if few else x["fee_burn_total"] * x["pass_prob"] * MANY, cur)
        rows.append((None, w["c_burn"], burn if few else w["more"].format(x=burn)))
    if squares and pay and pay["amount"] and paid:
        rows.append((None, w["c_first"], money(lang, pay["amount"])))
    return {"lang": lang, "title": w["title"], "lead": w["c_lead"].format(n=report["data"].get("n_trades")),
            "says": w["c_says"], "squares": squares, "rows": rows, "then": then, "small": small,
            "cannot": w["cannot"], "lines": [w["c_spent"], w["c_source"]],
            "foot": [w["c_note"], f"{w['tonight']} {w['help']}"],
            "cut": w["cut"], "limit": w["limit"], "when": w["c_when"], "rule": w["c_rule"], "sign": w["sign"]}


# ------------------------------------------------------------------------------- the sheet
INK, MUTED, LINE = colors.HexColor("#11182C"), colors.HexColor("#4B5669"), colors.HexColor("#B9CCD8")
BLUE = colors.HexColor("#0C54AC")


def _blank(n: int) -> str:
    return '<u width="0.7" offset="-2.5">' + "&nbsp;" * n + "</u>"


class Sheet(Flowable):
    """One whole page. The note stands at the foot, the rest runs down towards it, and whatever
    height is left goes to the lines people write on. Where a language needs more room than that,
    the type gets a little smaller, never the margins."""

    NOTE, WRITE = 64.5 * mm, 8.5 * mm

    def __init__(self, page: dict, fonts: tuple[str, str, str]):
        super().__init__()
        self.page, (self.head, self.text, self.bold) = page, fonts
        self.pitch = self.k = None              # height of a line to write on, and the type size

    def wrap(self, width, height):
        self.width, self.height = width, height
        return width, height

    def _text(self, text, width, size, lead=1.35, font=None, color=INK, align=0):
        size *= self.k
        p = Paragraph(text, ParagraphStyle("p", fontName=font or self.text, fontSize=size, leading=size * lead,
                                           textColor=color, alignment=align))
        return p, p.wrap(width, 999 * mm)[1]

    def _put(self, text, x, y, width, size, *a, **k):
        """A paragraph whose top is at y. Gives back where the next thing may start."""
        p, h = self._text(text, width, size, *a, **k)
        p.drawOn(self.c, x, y - h)
        return y - h

    @staticmethod
    def _plate(c, x, y, w, h, fill, line, r):
        from pdf_export import plate
        plate(c, x, y, w, h, fill, line, r)

    def draw(self):
        for self.k in (1, .97, .94, .91, .89):        # tried out on a sheet nobody sees
            self._body(Canvas(io.BytesIO()))
            if self.pitch >= self.WRITE:
                break
        self._body(self.canv)

    def _body(self, c):
        self.c, p, full = c, self.page, self.width
        c.saveState()
        q, h = self._text(escape(p["title"]), full - 44, 24, 1.1, self.head, colors.white)
        y = self.height - h - 22                 # blue, because on a road blue is where you rest
        self._plate(c, 0, y, full, h + 22, BLUE, colors.white, 10)
        q.drawOn(c, 22, y + 13)
        y = self._put(escape(p["lead"]), 0, y - 11, full, 11.5, 1.4)
        y = self._put(escape(p["says"]), 0, y - 14, full, 15, 1.2, self.head) - 5
        for row in p["rows"]:
            y = self._row(c, p, full, y, row)
        if p["then"]:
            q, h = self._text(escape(p["then"]), full - 28, 12, 1.35, self.bold)
            y -= h + 20
            self._plate(c, 0, y, full, h + 14, colors.HexColor(GOLD), INK, 7)
            q.drawOn(c, 14, y + 8)
        if p["small"]:
            y = self._put(escape(p["small"]), 0, y - 6, full, 9.5, 1.35, color=MUTED)
        y = self._put(escape(p["cannot"]), 0, y - 15, full, 15, 1.2, self.head)

        last = len(p["foot"]) - 1
        foot = [self._text(escape(t) + (f" <b>{HELP}</b>" if i == last else ""), full, 9.5, 1.35, color=MUTED)
                for i, t in enumerate(p["foot"])]
        ground = self.NOTE + 6 * mm
        self.pitch = (y - ground - sum(h + 3 for _, h in foot) - 9) / len(p["lines"])
        pitch = min(13.5 * mm, self.pitch)
        c.setStrokeColor(INK)
        c.setLineWidth(0.6)
        for label in p["lines"]:
            y -= pitch
            q, h = self._text(escape(label), 90 * mm, 11, 1.25)
            q.drawOn(c, 0, y - (2 if h < 16 else 8))
            c.line(94 * mm, y, full, y)
        y -= 9
        for q, h in foot:
            y -= h + 3
            q.drawOn(c, 0, y)
        self._note(c, p, full)
        c.restoreState()

    def _row(self, c, p, full, y, row):
        if row == "bar":
            x = 0.0
            for share, col in p["bar"]:
                c.setFillColor(colors.HexColor(col))
                c.rect(x, y - 18, share * full, 13, stroke=0, fill=1)
                x += share * full
            return y - 22
        if row == "squares":
            step = full / 50
            side, n = step * 0.84, 0
            for count, col in p["squares"]:
                c.setFillColor(colors.HexColor(col))
                for _ in range(count):
                    c.rect(n % 50 * step, y - side - 3 - n // 50 * step, side, side, stroke=0, fill=1)
                    n += 1
            return y - 2 * step - 7
        if row == "gap":
            return y - 5
        col, label, value = row
        left, size = (16, 13.5) if col else (0, 11)
        value = str(value)
        wide = min(86 * mm, c.stringWidth(value, self.bold, size * self.k) + 2)
        low = self._put(escape(value), full - wide, y - 4, wide, size, 1.25, self.bold, align=2)
        low = min(low, self._put(escape(label), left, y - (5 if col else 4), full - left - wide - 12, 12 if col else 11, 1.3))
        if col:
            c.setFillColor(colors.HexColor(col))
            c.rect(0, y - 17, 9, 9, stroke=0, fill=1)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.line(0, low - 4, full, low - 4)
        return low - 4

    def _note(self, c, p, full):
        """Below the dashed line: the limit, on paper, held by the mole's magnet."""
        top, wide = self.NOTE, 140 * mm
        x = (full - wide) / 2
        c.setStrokeColor(colors.HexColor("#7C8790"))
        c.setLineWidth(0.8)
        c.setDash(4, 3)
        c.line(0, top + 2 * mm, full, top + 2 * mm)
        c.setDash()
        self._put(escape(p["cut"]), 0, top + 1 * mm, full, 8.5, 1.3, color=MUTED)
        c.setStrokeColor(INK)
        c.setLineWidth(1)
        c.setLineWidth(1.8)
        c.roundRect(x, 0, wide, top - 10 * mm, 9, stroke=1, fill=0)
        c.setFillColor(colors.white)
        c.circle(full / 2, top - 10 * mm, 7.8 * mm, stroke=0, fill=1)
        if os.path.exists(MAGNET):
            c.drawImage(MAGNET, full / 2 - 7 * mm, top - 17 * mm, 14 * mm, 14 * mm, mask="auto")
        say = escape(p["when"])                  # a short line for a number of tries, a long one for an amount
        say = say.replace("{blank}", _blank(13), say.count("{blank}") - 1).replace("{blank}", _blank(26))
        y = self._put(escape(p["limit"]), x, top - 19 * mm, wide, 22, 1.15, self.head, align=1)
        y = self._put(say, x + 4 * mm, y - 5, wide - 8 * mm, 13, 1.5, self.bold, align=1)
        self._put(escape(p["rule"]), x + 5 * mm, y - 3, wide - 10 * mm, 10.5, 1.35, color=MUTED, align=1)
        c.setStrokeColor(INK)
        c.setLineWidth(0.6)
        for a in (x + 10 * mm, x + wide - 10 * mm - 50 * mm):
            c.line(a, 7 * mm, a + 50 * mm, 7 * mm)
            self._put(escape(p["sign"]), a, 6.5 * mm, 50 * mm, 8, 1.2, color=MUTED, align=1)


def add(el: list, page: dict, fonts) -> Sheet:
    """Put the page at the end of a report."""
    s = Sheet(page, fonts)
    el += [PageBreak(), s] if el else [s]
    return s


def sheet(page: dict, footer: str = "candorrealitycheck.com") -> bytes:
    """The page alone, to print and hand over without the rest of the report."""
    from pdf_export import _Doc
    doc = _Doc(page["title"], f"Candor RealityCheck   {footer}")
    add(doc.el, page, (doc.head, doc.text, doc.bold))
    return doc.build()
