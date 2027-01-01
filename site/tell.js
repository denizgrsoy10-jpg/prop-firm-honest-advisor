/* One page in plain words for the person at home. Everything is written in the browser; nothing is sent or stored. */
(function () {
  "use strict";
  /* The letter, sentence by sentence, in the language that is spoken at home.
     {in} put in, {out} taken back out, {left} left, {diff} the difference, {debt} borrowed, {limit} the limit, {since} the month it began, {date} the day it runs out. */
  const T = {
    en: { name: "English", who: ["Anna", "Tom"], dear: "{name},", no: "I have been trading online, with real money, and you didn't know. I should have told you. This is all of it, on one page.", some: "I have told you some of this before. This is all of it, on one page.", yes: "You know that I trade. This is where it stands today, on one page.",
      put: "Since {since} I have put in {in}. Today {left} is left.", back: "{out} came back out.", lost: "{diff} is gone.", won: "That is {diff} more.", even: "So far nothing is won and nothing is lost.", zero: "Since {since} I have put in {in}. All of it is gone.",
      debt: "{debt} of what I put in was borrowed. It has to be paid back, whatever happens to the rest.", debt0: "{debt} of what I put in was borrowed. It has to be paid back.", clean: "None of it was borrowed.", why: "Why I didn't tell you:", why1: "I was ashamed.", why2: "I thought I would win it back first.", why3: "I didn't want to worry you.",
      stop: "I have stopped. There are no open trades, and no new money goes in.", limit: "I would like to carry on, with one rule that belongs to both of us: when the account reaches {limit}, it is over. No new money goes in.", both: "I haven't decided what happens next. I would like us to decide it together.",
      date: "If I go on exactly as I have so far, the money runs out around {date}. That is not a feeling. It is my own numbers, played forward.", end: "You can look at the account whenever you want. Ask me anything.",
      card: ["Our limit", "When the account reaches", "it is over.", "We look at it together on the 1st of every month.", "It is closed", "What came home"],
      ask: ["If somebody gave you this page", "Can we look at the account together, now, on your screen?", "How much went in, in all, since the very first day?", "Is any of it borrowed? From whom, and until when?", "Are there trades still open? They can still lose.", "At what amount does it stop, and who checks?", "None of this has to be settled tonight.", "If it has become more than money, there is free help in many languages, for both of you:"] },
    es: { name: "Español", who: ["Lucía", "Marcos"], dear: "{name}:", no: "Llevo un tiempo haciendo trading por internet, con dinero real, y no lo sabías. Debí decírtelo. Aquí está todo, en una página.", some: "Una parte ya te la conté. Aquí está todo, en una página.", yes: "Ya sabes que hago trading. Así están las cosas hoy, en una página.",
      put: "Desde {since} he metido {in}. Hoy quedan {left}.", back: "He sacado {out}.", lost: "Se han perdido {diff}.", won: "Son {diff} más.", even: "Hasta ahora no he ganado ni perdido nada.", zero: "Desde {since} he metido {in}. No queda nada.",
      debt: "De ese dinero, {debt} eran prestados. Hay que devolverlos, pase lo que pase con el resto.", debt0: "De ese dinero, {debt} eran prestados. Hay que devolverlos.", clean: "Nada de eso era prestado.", why: "Por qué no te lo dije:", why1: "Me daba vergüenza.", why2: "Pensaba recuperarlo antes.", why3: "No quería preocuparte.",
      stop: "Lo he dejado. No hay operaciones abiertas y no entra más dinero.", limit: "Me gustaría seguir, con una sola regla que sea de los dos: si la cuenta baja a {limit}, se acabó. No entra más dinero.", both: "No he decidido qué pasa ahora. Me gustaría que lo decidamos juntos.",
      date: "Si sigo exactamente igual que hasta ahora, el dinero se acaba hacia el {date}. No es una corazonada: son mis propios números, llevados hacia delante.", end: "Puedes ver la cuenta cuando quieras. Pregúntame lo que sea.",
      card: ["Nuestro límite", "Si la cuenta baja a", "se acabó.", "La miramos juntos el día 1 de cada mes.", "Está cerrada", "Lo que volvió a casa"],
      ask: ["Si alguien te ha dado esta página", "¿Podemos mirar la cuenta juntos, ahora, en tu pantalla?", "¿Cuánto dinero ha entrado en total desde el primer día?", "¿Hay algo prestado? ¿De quién, y hasta cuándo?", "¿Quedan operaciones abiertas? Todavía pueden perder.", "¿En qué cantidad se para, y quién lo comprueba?", "Nada de esto tiene que resolverse esta noche.", "Si ya es algo más que dinero, hay ayuda gratuita en muchos idiomas, para los dos:"] },
    pt: { name: "Português", who: ["Ana", "João"], locale: "pt-BR", dear: "{name},", no: "Faz um tempo que eu opero no mercado pela internet, com dinheiro de verdade, e você não sabia. Eu devia ter contado. Está tudo aqui, em uma página.", some: "Uma parte eu já contei. Aqui está tudo, em uma página.", yes: "Você sabe que eu opero no mercado. É assim que as coisas estão hoje, em uma página.",
      put: "Desde {since} eu coloquei {in}. Hoje restam {left}.", back: "Eu tirei {out} de volta.", lost: "{diff} se foram.", won: "São {diff} a mais.", even: "Até agora não ganhei nem perdi nada.", zero: "Desde {since} eu coloquei {in}. Não sobrou nada.",
      debt: "Desse dinheiro, {debt} eram emprestados. Isso precisa ser pago, aconteça o que acontecer com o resto.", debt0: "Desse dinheiro, {debt} eram emprestados. Isso precisa ser pago.", clean: "Nada disso era emprestado.", why: "Por que eu não contei:", why1: "Tive vergonha.", why2: "Achei que ia recuperar antes.", why3: "Não queria preocupar você.",
      stop: "Eu parei. Não há operações abertas e não entra mais dinheiro.", limit: "Eu gostaria de continuar, com uma única regra que é de nós dois: se a conta cair para {limit}, acabou. Não entra mais dinheiro.", both: "Não decidi o que acontece agora. Quero que a gente decida junto.",
      date: "Se eu continuar exatamente como até agora, o dinheiro acaba por volta de {date}. Não é palpite: são os meus próprios números, levados adiante.", end: "Você pode olhar a conta quando quiser. Pode me perguntar qualquer coisa.",
      card: ["Nosso limite", "Se a conta cair para", "acabou.", "A gente olha junto todo dia 1º.", "Está encerrada", "O que voltou para casa"],
      ask: ["Se alguém deu esta página para você", "Podemos olhar a conta juntos, agora, na sua tela?", "Quanto dinheiro entrou no total, desde o primeiro dia?", "Tem dinheiro emprestado? De quem, e até quando?", "Ainda há operações abertas? Elas ainda podem perder.", "Em que valor isso para, e quem confere?", "Nada disso precisa ser resolvido hoje à noite.", "Se já virou mais do que dinheiro, há ajuda gratuita em muitos idiomas, para vocês dois:"] },
    fr: { name: "Français", who: ["Claire", "Paul"], dear: "{name},", no: "Je fais du trading en ligne depuis un moment, avec de l'argent réel, et tu ne le savais pas. J'aurais dû te le dire. Tout est ici, sur une page.", some: "Je t'en ai déjà dit une partie. Ici, il y a tout, sur une page.", yes: "Tu sais que je fais du trading. Voici où j'en suis aujourd'hui, sur une page.",
      put: "Depuis {since}, j'ai mis {in}. Aujourd'hui, il reste {left}.", back: "J'ai retiré {out}.", lost: "{diff} sont partis.", won: "C'est {diff} de plus.", even: "Pour l'instant, rien n'est gagné et rien n'est perdu.", zero: "Depuis {since}, j'ai mis {in}. Il ne reste rien.",
      debt: "Sur cet argent, {debt} étaient empruntés. Il faudra les rendre, quoi qu'il arrive au reste.", debt0: "Sur cet argent, {debt} étaient empruntés. Il faudra les rendre.", clean: "Rien n'était emprunté.", why: "Pourquoi je ne te l'ai pas dit :", why1: "J'avais honte.", why2: "Je pensais d'abord me refaire.", why3: "Je ne voulais pas t'inquiéter.",
      stop: "J'ai arrêté. Il n'y a plus de position ouverte, et je ne remets pas d'argent.", limit: "J'aimerais continuer, avec une seule règle, qui est à nous deux : si le compte descend à {limit}, c'est fini. Je ne remets pas d'argent.", both: "Je n'ai pas décidé de la suite. J'aimerais qu'on en décide ensemble.",
      date: "Si je continue exactement comme jusqu'ici, il n'y aura plus d'argent vers le {date}. Ce n'est pas une impression : ce sont mes propres chiffres, prolongés.", end: "Tu peux regarder le compte quand tu veux. Pose-moi toutes tes questions.",
      card: ["Notre limite", "Si le compte descend à", "c'est fini.", "On le regarde ensemble le 1er de chaque mois.", "C'est fermé", "Ce qui est rentré à la maison"],
      ask: ["Si on t'a donné cette page", "On peut regarder le compte ensemble, maintenant, sur ton écran ?", "Combien d'argent est entré en tout, depuis le premier jour ?", "Y a-t-il de l'argent emprunté ? À qui, et jusqu'à quand ?", "Reste-t-il des positions ouvertes ? Elles peuvent encore perdre.", "À quel montant ça s'arrête, et qui vérifie ?", "Rien de tout cela n'a besoin d'être réglé ce soir.", "Si c'est devenu plus qu'une question d'argent, il y a de l'aide gratuite, en plusieurs langues, pour vous deux :"] },
    de: { name: "Deutsch", who: ["Anna", "Jonas"], dear: "{name},", no: "ich trade seit einiger Zeit im Internet, mit echtem Geld, und du wusstest es nicht. Ich hätte es dir sagen müssen. Hier steht alles, auf einer Seite.", some: "einen Teil habe ich dir schon erzählt. Hier steht alles, auf einer Seite.", yes: "du weißt, dass ich trade. So steht es heute, auf einer Seite.",
      put: "Seit {since} habe ich {in} eingezahlt. Heute sind noch {left} da.", back: "{out} habe ich wieder abgehoben.", lost: "{diff} sind weg.", won: "Das sind {diff} mehr.", even: "Bisher ist nichts gewonnen und nichts verloren.", zero: "Seit {since} habe ich {in} eingezahlt. Davon ist nichts mehr da.",
      debt: "{debt} davon waren geliehen. Die müssen zurück, egal was mit dem Rest passiert.", debt0: "{debt} davon waren geliehen. Die müssen zurück.", clean: "Nichts davon war geliehen.", why: "Warum ich nichts gesagt habe:", why1: "Ich habe mich geschämt.", why2: "Ich wollte es erst zurückholen.", why3: "Ich wollte dir keine Sorgen machen.",
      stop: "Ich habe aufgehört. Es ist nichts mehr offen, und es kommt kein neues Geld dazu.", limit: "Ich möchte weitermachen, mit einer einzigen Regel, die uns beiden gehört: Wenn das Konto auf {limit} fällt, ist Schluss. Neues Geld kommt nicht dazu.", both: "Ich habe nicht entschieden, wie es weitergeht. Ich möchte es mit dir zusammen entscheiden.",
      date: "Wenn ich genau so weitermache wie bisher, ist das Geld um den {date} herum weg. Das ist kein Gefühl. Es sind meine eigenen Zahlen, weitergerechnet.", end: "Du kannst das Konto jederzeit ansehen. Frag mich alles.",
      card: ["Unsere Grenze", "Fällt das Konto auf", "ist Schluss.", "Am 1. jedes Monats sehen wir zusammen nach.", "Es ist geschlossen", "Nach Hause gekommen"],
      ask: ["Wenn dir jemand diese Seite gegeben hat", "Können wir uns das Konto zusammen ansehen, jetzt, auf deinem Bildschirm?", "Wie viel Geld ist insgesamt hineingeflossen, seit dem ersten Tag?", "Ist etwas davon geliehen? Von wem, und bis wann?", "Sind noch Trades offen? Sie können noch verlieren.", "Bei welchem Betrag ist Schluss, und wer schaut nach?", "Nichts davon muss heute Abend gelöst werden.", "Wenn es um mehr als Geld geht, gibt es kostenlose Hilfe in vielen Sprachen, für euch beide:"] },
    tr: { name: "Türkçe", who: ["Anna", "Tom"], dear: "{name},", no: "Bir süredir internetten, gerçek parayla trade yapıyorum ve senin haberin yoktu. Sana söylemem gerekirdi. Olan bitenin tamamı bu sayfada.", some: "Bir kısmını daha önce anlatmıştım. Tamamı bu sayfada.", yes: "Trade yaptığımı biliyorsun. Bugünkü durum bu sayfada.",
      put: "{since} ayından beri toplam {in} yatırdım. Bugün {left} kaldı.", back: "{out} geri çektim.", lost: "Yani {diff} gitti.", won: "Yani {diff} arttı.", even: "Şimdilik ne kazandım ne kaybettim.", zero: "{since} ayından beri toplam {in} yatırdım. Hepsi gitti.",
      debt: "Yatırdığım paranın {debt} tutarındaki kısmı borçtu. Kalan paraya ne olursa olsun, o borç ödenecek.", debt0: "Yatırdığım paranın {debt} tutarındaki kısmı borçtu. O borç ödenecek.", clean: "Hiçbiri borç değildi.", why: "Sana neden söylemedim:", why1: "Utandım.", why2: "Önce geri kazanırım sandım.", why3: "Seni üzmek istemedim.",
      stop: "Bıraktım. Açık işlem yok, yeni para da yatırmıyorum.", limit: "Devam etmek istiyorum, ama tek bir kuralla, o kural da ikimizin: hesap {limit} seviyesine inerse bu iş biter. Üstüne yeni para koymam.", both: "Bundan sonra ne olacağına tek başıma karar vermedim. Birlikte karar verelim istiyorum.",
      date: "Bugüne kadar yaptığım gibi devam edersem para {date} civarında biter. Bu bir his değil, kendi işlemlerimin hesabı.", end: "Hesaba istediğin zaman bakabilirsin. Ne sormak istersen sor.",
      card: ["Sınırımız", "Hesap buraya inerse", "bu iş biter.", "Her ayın 1'inde birlikte bakarız.", "Kapattım", "Eve dönen para"],
      ask: ["Bu sayfa sana verildiyse", "Hesaba şimdi, senin ekranından birlikte bakabilir miyiz?", "İlk günden bugüne toplam ne kadar para girdi?", "İçinde borç var mı? Kime, ne zamana kadar?", "Açık işlem var mı? Onlar hâlâ kaybedebilir.", "Hangi rakamda durulacak, kim kontrol edecek?", "Bunların hiçbiri bu gece çözülmek zorunda değil.", "Mesele paradan büyüdüyse, ikiniz için de birçok dilde ücretsiz destek var:"] },
    id: { name: "Bahasa Indonesia", who: ["Sari", "Budi"], dear: "{name},", no: "Selama ini saya trading online dengan uang sungguhan dan kamu tidak tahu. Seharusnya saya bilang dari awal. Semuanya ada di satu halaman ini.", some: "Sebagian sudah pernah saya ceritakan. Ini semuanya, dalam satu halaman.", yes: "Kamu sudah tahu saya trading. Ini keadaannya hari ini, dalam satu halaman.",
      put: "Sejak {since} saya sudah memasukkan {in}. Hari ini tersisa {left}.", back: "{out} sudah saya tarik kembali.", lost: "{diff} sudah hilang.", won: "Bertambah {diff}.", even: "Sejauh ini belum untung dan belum rugi.", zero: "Sejak {since} saya sudah memasukkan {in}. Semuanya habis.",
      debt: "Dari uang itu, {debt} adalah pinjaman. Itu tetap harus dibayar, apa pun yang terjadi dengan sisanya.", debt0: "Dari uang itu, {debt} adalah pinjaman. Itu tetap harus dibayar.", clean: "Tidak ada yang berasal dari pinjaman.", why: "Kenapa saya tidak bilang:", why1: "Saya malu.", why2: "Saya kira bisa mengembalikannya dulu.", why3: "Saya tidak mau membuatmu khawatir.",
      stop: "Saya sudah berhenti. Tidak ada transaksi yang masih terbuka dan tidak ada uang baru yang masuk.", limit: "Saya ingin melanjutkan, dengan satu aturan milik kita berdua: kalau akun turun sampai {limit}, selesai. Tidak ada uang baru yang masuk.", both: "Saya belum memutuskan langkah berikutnya. Saya ingin kita memutuskannya bersama.",
      date: "Kalau saya terus seperti sekarang, uangnya habis sekitar {date}. Ini bukan perasaan, ini hitungan dari angka saya sendiri.", end: "Kamu boleh melihat akunnya kapan saja. Tanyakan apa saja.",
      card: ["Batas kita", "Kalau akun turun sampai", "selesai.", "Kita lihat bersama setiap tanggal 1.", "Sudah ditutup", "Yang kembali ke rumah"],
      ask: ["Kalau seseorang memberimu halaman ini", "Bisakah kita lihat akunnya bersama, sekarang, di layarmu?", "Berapa total uang yang masuk sejak hari pertama?", "Ada yang dari pinjaman? Dari siapa, dan sampai kapan?", "Masih ada transaksi yang terbuka? Itu masih bisa rugi.", "Di angka berapa ini berhenti, dan siapa yang mengecek?", "Semua ini tidak harus selesai malam ini.", "Kalau ini sudah lebih dari soal uang, ada bantuan gratis dalam banyak bahasa, untuk kalian berdua:"] },
    hi: { name: "हिन्दी", who: ["नेहा", "अमित"], dear: "{name},", no: "कुछ समय से मेरी ऑनलाइन ट्रेडिंग चल रही है, असली पैसे से, और आपको पता नहीं था। मुझे पहले बताना चाहिए था। पूरी बात इस एक पन्ने पर है।", some: "कुछ बातें आपको पहले से पता हैं। पूरी बात इस एक पन्ने पर है।", yes: "मेरी ट्रेडिंग के बारे में आपको पता है। आज की स्थिति इस एक पन्ने पर है।",
      put: "{since} से अब तक मैंने कुल {in} डाले। आज {left} बचे हैं।", back: "{out} मैंने वापस निकाले।", lost: "{diff} चले गए।", won: "{diff} बढ़े हैं।", even: "अभी तक न फ़ायदा हुआ, न नुक़सान।", zero: "{since} से अब तक मैंने कुल {in} डाले। सब चला गया।",
      debt: "इसमें से {debt} उधार के थे। बाकी पैसे का जो भी हो, वह उधार चुकाना है।", debt0: "इसमें से {debt} उधार के थे। वह उधार चुकाना है।", clean: "इसमें कोई उधार नहीं था।", why: "पहले क्यों नहीं बताया:", why1: "मुझे शर्म आ रही थी।", why2: "सोचा था कि पहले वापस कमा लूँ।", why3: "आपको परेशान नहीं करना था।",
      stop: "मैंने बंद कर दिया है। कोई सौदा खुला नहीं है और नया पैसा नहीं जाएगा।", limit: "मेरी इच्छा इसे जारी रखने की है, पर एक नियम के साथ जो हम दोनों का होगा: खाता {limit} पर आ गया, तो यह खत्म। नया पैसा नहीं जाएगा।", both: "आगे क्या होगा, यह मैंने अकेले तय नहीं किया है। यह हम दोनों मिलकर तय करें।",
      date: "अगर सब ऐसे ही चलता रहा, तो पैसा {date} के आसपास खत्म हो जाएगा। यह अंदाज़ा नहीं, मेरे अपने आँकड़ों का हिसाब है।", end: "आप खाता कभी भी देख सकते हैं। जो पूछना हो, पूछिए।",
      card: ["हमारी सीमा", "खाता यहाँ तक आ गया, तो", "यह खत्म।", "हर महीने की 1 तारीख को साथ देखेंगे।", "बंद कर दिया", "जो घर वापस आया"],
      ask: ["अगर यह पन्ना किसी ने आपको दिया है", "क्या हम अभी, आपकी स्क्रीन पर, साथ में खाता देख सकते हैं?", "पहले दिन से अब तक कुल कितना पैसा गया?", "क्या इसमें उधार है? किसका, और कब तक चुकाना है?", "क्या कोई सौदा अभी खुला है? उसमें अब भी नुक़सान हो सकता है।", "किस रकम पर यह रुकेगा, और कौन देखेगा?", "इनमें से कुछ भी आज रात ही सुलझाना ज़रूरी नहीं है।", "अगर बात पैसे से आगे बढ़ गई है, तो आप दोनों के लिए कई भाषाओं में मुफ़्त मदद है:"] },
    ja: { name: "日本語", who: ["花子", "太郎"], dear: "{name}へ", no: "実は、しばらく前からネットで、本物のお金でトレードをしていました。もっと早く話すべきでした。全部、この1枚に書きました。", some: "一部は前に話しました。今度は全部です。この1枚に書きました。", yes: "トレードのことは知っていると思います。今の状況を、この1枚に書きました。",
      put: "{since}から、合計{in}を入れました。今残っているのは{left}です。", back: "そのうち{out}は引き出しました。", lost: "{diff}がなくなりました。", won: "{diff}増えました。", even: "今のところ、増えても減ってもいません。", zero: "{since}から、合計{in}を入れました。全部なくなりました。",
      debt: "入れたお金のうち{debt}は借りたお金です。残りがどうなっても、返さなければなりません。", debt0: "入れたお金のうち{debt}は借りたお金です。返さなければなりません。", clean: "借りたお金は入っていません。", why: "言えなかった理由：", why1: "恥ずかしかった。", why2: "取り返してから話そうと思っていた。", why3: "心配をかけたくなかった。",
      stop: "もうやめました。決済していない取引はなく、新しいお金も入れません。", limit: "続けたいと思っています。ただし、二人のルールを一つ決めさせてください。口座が{limit}まで減ったら、そこで終わりです。新しいお金は入れません。", both: "この先どうするかは、一人では決めていません。二人で決めたいです。",
      date: "これまでと同じやり方を続けると、{date}ごろにお金がなくなります。気分ではなく、自分の取引の数字から計算した日付です。", end: "口座はいつでも見てください。何でも聞いてください。",
      card: ["ふたりの約束", "口座がここまで減ったら", "そこで終わり。", "毎月1日に二人で見る。", "やめました", "家に戻ったお金"],
      ask: ["このページを渡された方へ", "今、あなたの画面で、一緒に口座を見られますか。", "最初の日から、全部でいくら入れましたか。", "借りたお金はありますか。誰から、いつまでですか。", "まだ決済していない取引はありますか。そこから、さらに減ることがあります。", "いくらになったらやめますか。誰が確認しますか。", "今夜、全部を決める必要はありません。", "お金だけの問題ではなくなっていたら、お二人とも無料で相談できます（多言語）："] },
    ko: { name: "한국어", who: ["지은", "민수"], dear: "{name}에게", no: "그동안 인터넷에서 실제 돈으로 트레이딩을 하면서 말하지 않았습니다. 진작 말했어야 했습니다. 전부 이 한 장에 적었습니다.", some: "일부는 전에 이야기했습니다. 이번에는 전부입니다. 이 한 장에 적었습니다.", yes: "제가 트레이딩을 하는 건 알고 있을 겁니다. 지금 상황을 이 한 장에 적었습니다.",
      put: "{since}부터 넣은 돈은 모두 {in}, 지금 남은 돈은 {left}입니다.", back: "다시 뺀 돈은 {out}입니다.", lost: "없어진 돈은 {diff}입니다.", won: "늘어난 돈은 {diff}입니다.", even: "지금까지는 번 것도 잃은 것도 없습니다.", zero: "{since}부터 넣은 돈은 모두 {in}입니다. 전부 없어졌습니다.",
      debt: "넣은 돈 가운데 빌린 돈은 {debt}입니다. 남은 돈이 어떻게 되든 갚아야 합니다.", debt0: "넣은 돈 가운데 빌린 돈은 {debt}입니다. 갚아야 합니다.", clean: "빌린 돈은 없습니다.", why: "말하지 못한 이유:", why1: "부끄러웠습니다.", why2: "되찾은 다음에 말하려고 했습니다.", why3: "걱정시키고 싶지 않았습니다.",
      stop: "이제 그만뒀습니다. 열려 있는 거래도 없고, 돈을 더 넣지도 않습니다.", limit: "계속하고 싶습니다. 다만 둘이 함께 지키는 규칙이 하나 있습니다. 계좌가 {limit}까지 줄면 거기서 끝입니다. 돈은 더 넣지 않습니다.", both: "앞으로 어떻게 할지 혼자 정하지 않았습니다. 같이 정하고 싶습니다.",
      date: "지금까지 하던 대로 계속하면 {date}쯤 돈이 다 떨어집니다. 느낌이 아니라 제 거래 기록으로 계산한 날짜입니다.", end: "계좌는 언제든지 봐도 됩니다. 무엇이든 물어보세요.",
      card: ["우리의 약속", "계좌가 여기까지 줄면", "거기서 끝.", "매달 1일에 같이 확인한다.", "그만뒀습니다", "집으로 돌아온 돈"],
      ask: ["누군가 이 종이를 건넸다면", "지금, 당신 화면으로 계좌를 같이 볼 수 있을까요?", "첫날부터 지금까지 모두 얼마가 들어갔나요?", "빌린 돈이 있나요? 누구에게, 언제까지 갚아야 하나요?", "아직 열려 있는 거래가 있나요? 거기서 더 잃을 수 있습니다.", "얼마가 되면 멈추고, 누가 확인하나요?", "오늘 밤에 다 정하지 않아도 됩니다.", "돈 이상의 문제가 되었다면, 두 사람 모두 여러 언어로 무료 도움을 받을 수 있습니다:"] },
    zh: { name: "中文", who: ["小美", "阿明"], locale: "zh-CN", dear: "{name}：", no: "我一直在网上用真钱做交易，没有告诉你。我早就该说的。所有情况都写在这一页上。", some: "有一部分我之前说过。这是全部，写在这一页上。", yes: "你知道我在做交易。现在的情况写在这一页上。",
      put: "从{since}到现在，我一共投入了{in}，现在还剩{left}。", back: "我取出了{out}。", lost: "亏掉了{diff}。", won: "多了{diff}。", even: "目前不赚不亏。", zero: "从{since}到现在，我一共投入了{in}，全部亏光了。",
      debt: "其中{debt}是借来的。剩下的钱不管怎样，这笔债都要还。", debt0: "其中{debt}是借来的。这笔债要还。", clean: "这里面没有借来的钱。", why: "没有告诉你的原因：", why1: "我觉得丢脸。", why2: "我想先赚回来再说。", why3: "我不想让你担心。",
      stop: "我已经停了。没有未平仓的交易，也不会再投钱。", limit: "我想继续，但有一条我们两个人共同的规矩：账户跌到{limit}，就到此为止。不会再投钱。", both: "接下来怎么办，我没有自己决定。我想和你一起决定。",
      date: "如果照现在这样做下去，钱大约会在{date}用完。这不是感觉，是用我自己的交易数据算出来的。", end: "账户你随时可以看。想问什么都可以问。",
      card: ["我们的约定", "账户跌到这里", "就到此为止。", "每月1号一起看一次。", "已经停了", "回到家里的钱"],
      ask: ["如果有人把这一页交给了你", "现在能一起在你的屏幕上看看账户吗？", "从第一天到现在，一共投了多少钱？", "有没有借来的钱？向谁借的，什么时候要还？", "还有没有未平仓的交易？它们还可能继续亏。", "到多少钱就停，由谁来检查？", "这些都不必今晚就解决。", "如果已经不只是钱的问题，你们两个人都可以在这里得到多语言的免费帮助："] }
  };

  const locale = (o) => T[o.lang].locale || o.lang;
  const money = (o, x) => new Intl.NumberFormat(locale(o), { style: "currency", currency: o.cur, maximumFractionDigits: 0 }).format(Math.round(Math.abs(x)));
  const month = (o) => { const d = new Date(o.now || Date.now()); d.setDate(1); d.setMonth(d.getMonth() - Math.round(o.months)); return new Intl.DateTimeFormat(locale(o), { month: "long", year: "numeric" }).format(d); };
  const day = (o, d) => new Intl.DateTimeFormat(locale(o), { day: "numeric", month: "long", year: "numeric" }).format(d);
  /* The paragraphs of the letter. Every amount that was typed in is in it: a page that leaves something out is worse than no page. */
  function write(o) {
    const t = T[o.lang], out = o.out || 0, diff = o.left - o.put + out, glue = /^(ja|zh)$/.test(o.lang) ? "" : " ";
    const say = (s) => s.replace(/\{(\w+)\}/g, (_, k) => ({ name: o.name, since: month(o), in: money(o, o.put), out: money(o, out), left: money(o, o.left), diff: money(o, diff), debt: money(o, o.debt), limit: money(o, o.limit), date: o.date ? day(o, o.date) : "" })[k]);
    const p = [say(t.dear), say(t[o.know])], sum = o.left <= 0 && !out ? t.zero : t.put + glue + (out ? t.back + glue : "") + (Math.abs(diff) < .5 ? t.even : diff < 0 ? t.lost : t.won);
    p.push(say(sum + glue + (o.debt <= 0 ? t.clean : o.left > 0 ? t.debt : t.debt0)));
    if (o.know !== "yes" && o.why.length) p.push([t.why].concat(o.why.map((k) => t["why" + k])).join(glue));
    if (o.date && o.next !== "stop" && o.left > 0) p.push(say(t.date));
    p.push(say(t[o.next])); p.push(say(t.end)); if (o.me) p.push(o.me);
    return p;
  }
  window.TELL = { write: write, T: T };
  const S = window.SHARE, form = document.getElementById("tell");
  if (!form) return;
  const $ = S.$, pick = (n) => document.querySelector("[name=" + n + "]:checked").value;
  const input = () => ({ lang: $("lang").value, cur: $("cur").value, name: $("name").value.trim() || "...", me: $("me").value.trim(), put: S.num("put"), out: S.num("out"), left: S.num("left"), months: Math.min(600, S.num("months")), debt: S.num("debt"),
    know: pick("know"), next: pick("next"), limit: S.num("limit"), why: Array.from(document.querySelectorAll("[name=why]:checked"), (n) => n.value), date: $("day").value ? new Date($("day").value + "T12:00:00") : null });

  /* A note on a fridge door: the limit the two of them agreed on. */
  function note(canvas, W, H, scale, o) {
    const g = S.sheet(canvas, W, H, scale), h = H / W * 1000, c = T[o.lang].card, ink = "#16241D", closed = o.next === "stop", x = 210, y = 96, w = 580, hh = h - 190, mid = x + w / 2;
    g.fillStyle = "#BFD3C6"; g.fillRect(0, 0, 1000, h); g.fillStyle = "#CCDDD2"; g.fillRect(0, 0, 1000, h * .74); g.fillStyle = "rgba(22,36,29,.16)"; g.fillRect(0, h * .74, 1000, 5); g.fillStyle = "rgba(255,255,255,.5)"; g.fillRect(0, h * .74 + 5, 1000, 4);
    g.fillStyle = "#F6F8F3"; g.fillRect(46, h * .2, 26, h * .4); g.fillStyle = "rgba(22,36,29,.14)"; g.fillRect(72, h * .2 + 8, 9, h * .4);
    g.save(); g.translate(mid, y); g.rotate(.022); g.translate(-mid, -y);
    g.fillStyle = "rgba(14,33,25,.18)"; g.fillRect(x + 12, y + 16, w, hh); g.fillStyle = "#FDFEFA"; g.fillRect(x, y, w, hh);
    const line = (text, yy, size, weight, face, color) => { g.fillStyle = color || ink; const f = weight + " #px " + face; size = S.fit(g, [text], w - 80, size, f); g.font = f.replace("#", size); g.fillText(text, mid, yy); };
    const head = "Besley,Georgia,\"Hiragino Mincho ProN\",\"Noto Serif CJK JP\",serif", body = "\"National Park\",\"Hiragino Sans\",\"Noto Sans CJK JP\",\"Noto Sans Devanagari\",sans-serif"; g.textAlign = "center";
    line(closed ? c[4] : c[0], y + 168, 66, 800, head); line(closed ? c[5] : c[1], y + 250, 37, 500, body, "#4F6057");
    if (o.next === "both") { g.fillStyle = ink; g.fillRect(mid - 170, y + 372, 340, 5); } else line(money(o, closed ? o.left : o.limit), y + 372, 124, 800, head, "#2E5E3E");
    if (closed) line(day(o, new Date()), y + 458, 42, 600, body); else { line(c[2], y + 462, 48, 700, body); line(c[3], y + 524, 32, 500, body, "#4F6057"); }
    g.fillStyle = ink; g.fillRect(x + 54, y + hh - 62, 200, 3); g.fillRect(x + w - 254, y + hh - 62, 200, 3); g.textAlign = "left"; g.restore();
    g.fillStyle = "rgba(14,33,25,.25)"; g.beginPath(); g.arc(mid + 5, y + 20, 56, 0, 7); g.fill(); g.fillStyle = "#2E5E3E"; g.beginPath(); g.arc(mid, y + 12, 56, 0, 7); g.fill();
    g.save(); g.translate(mid - 47, y - 32); g.scale(.41, .41); S.mole(g, { fur: "#F6F8F3", eye: "#2E5E3E", iron: "#F6F8F3", flame: "#F4B62C" }); g.restore();
  }
  window.TELL.note = note;

  let shown = null, touched = false;
  function paint() {
    if (!shown) return;
    const box = $("note"), W = Math.max(280, box.parentNode.clientWidth); box.style.height = Math.round(W * .86) + "px"; note(box, W, Math.round(W * .86), Math.min(3, window.devicePixelRatio || 1), shown);
    const c = T[shown.lang].card, a = T[shown.lang].ask, q = $("asks"); q.lang = locale(shown); $("ask-t").textContent = a[0]; $("ask-l").innerHTML = ""; for (const t of a.slice(1, 6)) $("ask-l").appendChild(document.createElement("li")).textContent = t; $("ask-c").textContent = a[6]; $("ask-h").textContent = a[7] + " ";
    box.setAttribute("aria-label", "A note on a fridge door. " + (shown.next === "stop" ? c[4] + ". " + c[5] + ": " + money(shown, shown.left) : c[0] + ". " + c[1] + " " + (shown.next === "both" ? "..." : money(shown, shown.limit)) + " " + c[2]));
  }
  function draw() {
    const o = input(); $("limit-in").hidden = o.next !== "limit"; $("why-in").hidden = o.know === "yes";
    const miss = !o.put ? "Put in the money that went in, all of it, since the first day." : $("debt").value === "" ? "Say how much of it was borrowed. Put 0 if none of it was." : o.debt > o.put ? "The borrowed part can't be more than the money that went in." : o.next === "limit" && o.left <= 0 ? "There is nothing left to carry on with. Pick another answer under What happens now." : o.next === "limit" && !(o.limit > 0 && o.limit < o.left) ? "The limit has to be below the money that is left." : "";
    $("miss").textContent = miss; $("miss").hidden = !miss; document.querySelectorAll(".found").forEach((n) => { n.hidden = !!miss; }); if (miss) return;
    $("note-box").hidden = o.next === "stop" && o.left <= 0;
    shown = o; touched = false; const box = $("letter"); box.lang = locale(o); box.innerHTML = ""; for (const t of write(o)) box.appendChild(document.createElement("p")).textContent = t; paint();
  }
  const text = () => Array.from($("letter").querySelectorAll("p"), (p) => p.textContent.trim()).filter(Boolean).join("\n\n") || $("letter").innerText;
  for (const k in T) { const n = $("lang").appendChild(document.createElement("option")); n.value = k; n.textContent = T[k].name; }
  /* the two invented names follow the language until somebody types a real one */
  const names = () => { for (const [id, i] of [["name", 0], ["me", 1]]) if (Object.keys(T).some((k) => T[k].who[i] === $(id).value)) $(id).value = T[$("lang").value].who[i]; };
  names(); $("lang").addEventListener("input", names);
  $("letter").addEventListener("input", () => { if (!touched) { touched = true; S.say("Your own words are in. If you change a number, the page is written again without them."); } });
  $("copy").addEventListener("click", () => S.copy(text(), "Copied. It is only on your clipboard, not on our side."));
  $("print").addEventListener("click", () => window.print());
  $("save").addEventListener("click", () => S.save("our-limit.png", (c) => note(c, 1080, 1080, 1, shown), "Saved. Print it, sign it, put it on the fridge."));
  /* Amounts handed over by the other pages or the app. They are taken out of the address at once. */
  const q = new URLSearchParams(location.hash.slice(1));
  if (+q.get("left") >= 0 && q.get("left") !== null) {
    for (const [k, id] of [["in", "put"], ["out", "out"], ["left", "left"], ["m", "months"], ["debt", "debt"]]) $(id).value = q.get(k) !== null && +q.get(k) >= 0 ? +q.get(k) : "";
    $("limit").value = Math.round(+q.get("left") * .7); if (/^\d{4}-\d\d-\d\d$/.test(q.get("day") || "")) $("day").value = q.get("day");
    $("name").value = $("me").value = ""; document.querySelectorAll("[name=why]").forEach((n) => { n.checked = false; }); if (!+q.get("left")) document.querySelector("[name=next][value=both]").checked = true;
    $("example").textContent = "These amounts came with you. Check them and the currency. Money that went in later may be missing."; try { history.replaceState(null, "", location.pathname); } catch (e) {}
  }
  draw(); S.live(form, draw, paint);
})();
