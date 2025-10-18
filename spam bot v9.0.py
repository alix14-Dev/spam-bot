import telebot
from telebot import types
from datetime import datetime, timedelta
import threading
import time
import requests

# ====== إعدادات ======
TOKEN = "8048956583:AAHAKLyV2Xw1g5yDe575j60_HINilndlu1Q"
VERIFY_GROUP = -4955619035
LOG_GROUP = -4970708113
TICKET_GROUP = -4901092071  # مجموعة التذاكر الجديدة
OWNER_ID = 8281614678
BOT_USERNAME = "ali_spam_bot"

bot = telebot.TeleBot(TOKEN)

# ====== بيانات المستخدمين ======
verified_users = set()
user_data = {}  # {'name','phone','username'}
user_lang = {}  # 'ar', 'en', 'es', 'de', 'it', 'fr', 'ru', 'zh', 'ja', 'tr'
stop_flag = {}
selected_number = {}
selected_message = {}
selected_target = {}
selected_media = {}  # {'type': 'text/photo', 'file_id': None}
target_data_db = {}  # حفظ بيانات كل ID سبق التعامل معه
sending_status = {}  # متابعة حالة الإرسال لكل مستخدم

# ====== بيانات الحظر والكتم ======
banned_users = set()
blocked_users = set()
muted_users = {}  # {user_id: {'unmute_time': datetime, 'reason': str}}
ban_reasons = {}  # {user_id: reason}

# ====== كلمات المرور ورسائل ======
PASSWORD_MAIN = "spam00"

MSG_PROMPT = {
    'ar': "حتى تستطيع استخدام البوت يجب ان توثق نفسك وبعدها اضغط /start",
    'en': "To use the bot, please verify yourself first and then press /start",
    'es': "Para usar el bot, primero debes verificarte y luego presiona /start",
    'de': "Um den Bot zu nutzen, verifizieren Sie sich zuerst und drücken Sie dann /start",
    'it': "Per usare il bot, verifica prima te stesso e poi premi /start",
    'fr': "Pour utiliser le bot, veuillez vous vérifier puis appuyez sur /start",
    'ru': "Чтобы использовать бота, сначала подтвердите себя, затем нажмите /start",
    'zh': "要使用机器人，请先验证自己，然后按 /start",
    'ja': "ボットを使用するには、まず本人確認をしてから /start を押してください",
    'tr': "Botu kullanmak için önce kendinizi doğrulayın ve ardından /start'a basın"
}

# ====== رسائل الحظر والكتم ======
MSG_BANNED = {
    'ar': "⛔ انت محظور من الإدارة وذلك بسبب: {reason}",
    'en': "⛔ You are banned by administration due to: {reason}",
    'es': "⛔ Estás prohibido por la administración debido a: {reason}",
    'de': "⛔ Sie sind von der Administration gesperrt wegen: {reason}",
    'it': "⛔ Sei bannato dall'amministrazione a causa di: {reason}",
    'fr': "⛔ Vous êtes banni par l'administration en raison de: {reason}",
    'ru': "⛔ Вы забанены администрацией по причине: {reason}",
    'zh': "⛔ 您已被管理员禁止，原因: {reason}",
    'ja': "⛔ あなたは管理により禁止されています。理由: {reason}",
    'tr': "⛔ Yönetim tarafından yasaklandınız, nedeni: {reason}"
}

MSG_MUTED = {
    'ar': "🔇 انت مكتوم من الإدارة لمدة {minutes} دقيقة\nمن الساعة {mute_time} إلى الساعة {unmute_time}\nوذلك بسبب: {reason}",
    'en': "🔇 You are muted by administration for {minutes} minutes\nFrom {mute_time} to {unmute_time}\nDue to: {reason}",
    'es': "🔇 Estás silenciado por la administración por {minutes} minutos\nDe {mute_time} a {unmute_time}\nDebido a: {reason}",
    'de': "🔇 Sie sind von der Administration für {minutes} Minuten stummgeschaltet\nVon {mute_time} bis {unmute_time}\nGrund: {reason}",
    'it': "🔇 Sei mutato dall'amministrazione per {minutes} minuti\nDalle {mute_time} alle {unmute_time}\nA causa di: {reason}",
    'fr': "🔇 Vous êtes muet par l'administration pendant {minutes} minutes\nDe {mute_time} à {unmute_time}\nEn raison de: {reason}",
    'ru': "🔇 Вы заглушены администрацией на {minutes} минут\nС {mute_time} до {unmute_time}\nПо причине: {reason}",
    'zh': "🔇 您被管理员禁言 {minutes} 分钟\n从 {mute_time} 到 {unmute_time}\n原因: {reason}",
    'ja': "🔇 あなたは管理により{minutes}分間ミュートされています\n{mute_time}から{unmute_time}まで\n理由: {reason}",
    'tr': "🔇 Yönetim tarafından {minutes} dakika susturuldunuz\n{mute_time} - {unmute_time} arası\nNedeni: {reason}"
}

# ====== رسائل البدء والإيقاف ======
MSG_START_SENDING = {
    'ar': "🚀 بدأ الإرسال إلى الهدف...",
    'en': "🚀 Started sending to target...",
    'es': "🚀 Comenzó el envío al objetivo...",
    'de': "🚀 Sendung an Ziel gestartet...",
    'it': "🚀 Invio al destinatario iniziato...",
    'fr': "🚀 Envoi vers la cible commencé...",
    'ru': "🚀 Начата отправка цели...",
    'zh': "🚀 开始向目标发送...",
    'ja': "🚀 ターゲットへの送信を開始しました...",
    'tr': "🚀 Hedefe gönderim başladı..."
}

MSG_STOP_SENDING = {
    'ar': "🛑 تم إيقاف الإرسال بنجاح!",
    'en': "🛑 Sending stopped successfully!",
    'es': "🛑 ¡Envío detenido con éxito!",
    'de': "🛑 Sendung erfolgreich gestoppt!",
    'it': "🛑 Invio interrotto con successo!",
    'fr': "🛑 Envoi arrêté avec succès !",
    'ru': "🛑 Отправка успешно остановлена!",
    'zh': "🛑 发送已成功停止！",
    'ja': "🛑 送信が正常に停止されました！",
    'tr': "🛑 Gönderim başarıyla durduruldu!"
}

MSG_COMPLETED = {
    'ar': "✅ تم الانتهاء من الإرسال بنجاح!",
    'en': "✅ Sending completed successfully!",
    'es': "✅ ¡Envío completado con éxito!",
    'de': "✅ Sendung erfolgreich abgeschlossen!",
    'it': "✅ Invio completato con successo!",
    'fr': "✅ Envoi terminé avec succès !",
    'ru': "✅ Отправка успешно завершена!",
    'zh': "✅ 发送成功完成！",
    'ja': "✅ 送信が正常に完了しました！",
    'tr': "✅ Gönderim başarıyla tamamlandı!"
}

MSG_AFTER_VERIFY = {
    'ar': "مبروك تم توثيقك! اضغط /start لبدء استخدام البوت",
    'en': "Congratulations, you are verified! Press /start to start using the bot",
    'es': "¡Felicidades, estás verificado! Presiona /start para usar el bot",
    'de': "Herzlichen Glückwunsch, du bist verifiziert! Drücke /start, um den Bot zu benutzen",
    'it': "Congratulazioni, sei verificato! Premi /start per usare il bot",
    'fr': "Félicitations, vous êtes vérifié ! Appuyez sur /start pour utiliser le bot",
    'ru': "Поздравляем, вы прошли проверку! Нажмите /start, чтобы использовать бота",
    'zh': "恭喜，您已验证！按 /start 开始使用机器人",
    'ja': "おめでとうございます、認証が完了しました！ /start を押してボットを開始してください",
    'tr': "Tebrikler, doğrulandınız! Botu kullanmak için /start'a basın"
}

MSG_ASK_PASSWORD = {
    'ar': "اكتب كلمة السر لتستطيع استخدام البوت.",
    'en': "Enter the password to use the bot.",
    'es': "Ingrese la contraseña para usar el bot.",
    'de': "Geben Sie das Passwort ein, um den Bot zu verwenden.",
    'it': "Inserisci la password per usare il bot.",
    'fr': "Entrez le mot de passe pour utiliser le bot.",
    'ru': "Введите пароль, чтобы использовать бота.",
    'zh': "输入密码以使用机器人。",
    'ja': "ボットを使用するにはパスワードを入力してください。",
    'tr': "Botu kullanmak için şifreyi girin."
}

MSG_WRONG_PASSWORD = {
    'ar': "كلمة السر خاطئة!",
    'en': "Wrong password!",
    'es': "¡Contraseña incorrecta!",
    'de': "Falsches Passwort!",
    'it': "Password errata!",
    'fr': "Mot de passe incorrect !",
    'ru': "Неверный пароль!",
    'zh': "密码错误！",
    'ja': "パスワードが間違っています！",
    'tr': "Yanlış şifre!"
}

# ====== رسائل التذاكر ======
MSG_TICKET_SENT = {
    'ar': "✅ تم إرسال تذكرتك للإدارة بنجاح!",
    'en': "✅ Your ticket has been sent to administration successfully!",
    'es': "✅ ¡Tu ticket ha sido enviado a la administración con éxito!",
    'de': "✅ Ihr Ticket wurde erfolgreich an die Verwaltung gesendet!",
    'it': "✅ Il tuo ticket è stato inviato all'amministrazione con successo!",
    'fr': "✅ Votre ticket a été envoyé à l'administration avec succès !",
    'ru': "✅ Ваш тикет успешно отправлен администрации!",
    'zh': "✅ 您的工单已成功发送给管理员！",
    'ja': "✅ チケットが管理者に正常に送信されました！",
    'tr': "✅ Biletiniz yönetime başarıyla gönderildi!"
}

MSG_ASK_TICKET = {
    'ar': "📝 اكتب رسالة التذكرة:",
    'en': "📝 Write your ticket message:",
    'es': "📝 Escribe tu mensaje de ticket:",
    'de': "📝 Schreiben Sie Ihre Ticket-Nachricht:",
    'it': "📝 Scrivi il tuo messaggio del ticket:",
    'fr': "📝 Écrivez votre message de ticket :",
    'ru': "📝 Напишите сообщение для тикета:",
    'zh': "📝 写下您的工单消息：",
    'ja': "📝 チケットメッセージを書いてください：",
    'tr': "📝 Bilet mesajınızı yazın:"
}

# ====== أوامر البوت ======
bot.set_my_commands([
    telebot.types.BotCommand("start", "بدء استخدام البوت"),
    telebot.types.BotCommand("set", "تغيير اللغة"),
    telebot.types.BotCommand("refresh", "تحديث الإعدادات"),
    telebot.types.BotCommand("ticket", "إرسال تذكرة للإدارة"),
    telebot.types.BotCommand("admin", "لوحة التحكم - المطور فقط"),
])

# ====== قوائم ======
def language_menu():
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("🇪🇬 عربي", callback_data="lang_ar"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")
    )
    markup.row(
        types.InlineKeyboardButton("🇪🇸 Español", callback_data="lang_es"),
        types.InlineKeyboardButton("🇩🇪 Deutsch", callback_data="lang_de")
    )
    markup.row(
        types.InlineKeyboardButton("🇮🇹 Italiano", callback_data="lang_it"),
        types.InlineKeyboardButton("🇫🇷 Français", callback_data="lang_fr")
    )
    markup.row(
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru"),
        types.InlineKeyboardButton("🇨🇳 中文", callback_data="lang_zh")
    )
    markup.row(
        types.InlineKeyboardButton("🇯🇵 日本語", callback_data="lang_ja"),
        types.InlineKeyboardButton("🇹🇷 Türkçe", callback_data="lang_tr")
    )
    return markup

def contact_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(types.KeyboardButton("📞", request_contact=True))
    return kb

def media_type_menu(lang):
    """قائمة اختيار نوع الوسائط"""
    markup = types.InlineKeyboardMarkup()
    
    if lang == 'ar':
        markup.row(types.InlineKeyboardButton("📝 نص فقط", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ صورة", callback_data="media_photo"))
    
    elif lang == 'en':
        markup.row(types.InlineKeyboardButton("📝 Text only", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Photo", callback_data="media_photo"))
    
    elif lang == 'es':
        markup.row(types.InlineKeyboardButton("📝 Solo texto", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Foto", callback_data="media_photo"))
    
    elif lang == 'de':
        markup.row(types.InlineKeyboardButton("📝 Nur Text", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Foto", callback_data="media_photo"))
    
    elif lang == 'it':
        markup.row(types.InlineKeyboardButton("📝 Solo testo", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Foto", callback_data="media_photo"))
    
    elif lang == 'fr':
        markup.row(types.InlineKeyboardButton("📝 Texte seulement", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Photo", callback_data="media_photo"))
    
    elif lang == 'ru':
        markup.row(types.InlineKeyboardButton("📝 Только текст", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Фото", callback_data="media_photo"))
    
    elif lang == 'zh':
        markup.row(types.InlineKeyboardButton("📝 仅文本", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ 图片", callback_data="media_photo"))
    
    elif lang == 'ja':
        markup.row(types.InlineKeyboardButton("📝 テキストのみ", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ 写真", callback_data="media_photo"))
    
    elif lang == 'tr':
        markup.row(types.InlineKeyboardButton("📝 Sadece metin", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Fotoğraf", callback_data="media_photo"))
    
    else:  # Default English
        markup.row(types.InlineKeyboardButton("📝 Text only", callback_data="media_text"))
        markup.row(types.InlineKeyboardButton("🖼️ Photo", callback_data="media_photo"))
    
    return markup

def target_input_menu(lang):
    markup = types.InlineKeyboardMarkup()
    
    if lang == 'ar':
        markup.row(types.InlineKeyboardButton("ادخل ايدي الشخص المستقبل", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 إنشاء رابط للمستقبل", callback_data="generate_link"))
    
    elif lang == 'en':
        markup.row(types.InlineKeyboardButton("Enter target ID", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Generate target link", callback_data="generate_link"))
    
    elif lang == 'es':
        markup.row(types.InlineKeyboardButton("Ingresar ID del objetivo", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Generar enlace objetivo", callback_data="generate_link"))
    
    elif lang == 'de':
        markup.row(types.InlineKeyboardButton("Ziel-ID eingeben", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Ziel-Link generieren", callback_data="generate_link"))
    
    elif lang == 'it':
        markup.row(types.InlineKeyboardButton("Inserisci ID destinatario", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Genera link destinatario", callback_data="generate_link"))
    
    elif lang == 'fr':
        markup.row(types.InlineKeyboardButton("Entrer l'ID cible", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Générer le lien cible", callback_data="generate_link"))
    
    elif lang == 'ru':
        markup.row(types.InlineKeyboardButton("Введите ID получателя", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Создать ссылку получателя", callback_data="generate_link"))
    
    elif lang == 'zh':
        markup.row(types.InlineKeyboardButton("输入目标ID", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 生成目标链接", callback_data="generate_link"))
    
    elif lang == 'ja':
        markup.row(types.InlineKeyboardButton("ターゲットIDを入力", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 ターゲットリンクを生成", callback_data="generate_link"))
    
    elif lang == 'tr':
        markup.row(types.InlineKeyboardButton("Hedef ID girin", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Hedef bağlantısı oluştur", callback_data="generate_link"))
    
    else:  # Default English
        markup.row(types.InlineKeyboardButton("Enter target ID", callback_data="input_id"))
        markup.row(types.InlineKeyboardButton("🔗 Generate target link", callback_data="generate_link"))
    
    return markup

def generate_link_menu(lang):
    """قائمة إنشاء الروابط"""
    markup = types.InlineKeyboardMarkup()
    
    if lang == 'ar':
        markup.row(types.InlineKeyboardButton("🔗 رابط عام للبوت", callback_data="link_general"))
    else:
        markup.row(types.InlineKeyboardButton("🔗 General bot link", callback_data="link_general"))
    
    return markup

def admin_menu():
    """قائمة الأدمن"""
    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("1- Block (ID)", callback_data="admin_block"),
        types.InlineKeyboardButton("2- Unblock (ID)", callback_data="admin_unblock")
    )
    markup.row(
        types.InlineKeyboardButton("3- Ban (ID)", callback_data="admin_ban"),
        types.InlineKeyboardButton("4- Unban (ID)", callback_data="admin_unban")
    )
    markup.row(
        types.InlineKeyboardButton("5- Mute (ID)", callback_data="admin_mute"),
        types.InlineKeyboardButton("6- Unmute (ID)", callback_data="admin_unmute")
    )
    markup.row(
        types.InlineKeyboardButton("7- Banned users", callback_data="admin_banned"),
        types.InlineKeyboardButton("8- Muted users", callback_data="admin_muted")
    )
    return markup

def ban_reasons_menu():
    """قائمة أسباب الحظر"""
    markup = types.InlineKeyboardMarkup()
    markup.row(types.InlineKeyboardButton("انتهاك الشروط", callback_data="ban_violation"))
    markup.row(types.InlineKeyboardButton("إساءة استخدام", callback_data="ban_abuse"))
    markup.row(types.InlineKeyboardButton("سلوك غير لائق", callback_data="ban_behavior"))
    markup.row(types.InlineKeyboardButton("سبب آخر", callback_data="ban_other"))
    return markup

# ====== دوال جديدة للتعامل مع المستقبل الجديد ======
def send_message_direct(target_id, message_text):
    """إرسال رسالة مباشرة بدون رسائل ترحيب"""
    try:
        bot.send_message(target_id, message_text)
        return True
    except:
        return False

def send_photo_direct(target_id, photo_file_id, caption=None):
    """إرسال صورة مباشرة"""
    try:
        bot.send_photo(target_id, photo_file_id, caption=caption)
        return True
    except:
        return False

def initialize_target_chat(target_id):
    """محاولة فتح شات مع المستقبل (بدون إرسال رسائل ترحيب)"""
    
    # الطريقة 1: استخدام sendChatAction فقط (بدون إرسال رسالة)
    try:
        bot.send_chat_action(target_id, 'typing')
        return True
    except:
        pass
    
    # الطريقة 2: استخدام الرابط المباشر
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendChatAction"
        data = {"chat_id": target_id, "action": "typing"}
        response = requests.post(url, json=data, timeout=5)
        if response.status_code == 200:
            return True
    except:
        pass
    
    return False

def send_message_to_target(target_id, media_data, max_retries=2):
    """إرسال رسالة أو صورة لهدف مع محاولات متعددة"""
    
    for attempt in range(max_retries):
        try:
            # أولاً: نحاول نفتح الشات (بدون إرسال رسالة ترحيب)
            initialize_target_chat(target_id)
            
            # ثانياً: نرسل الوسائط الفعلية مباشرة
            if media_data['type'] == 'text':
                bot.send_message(target_id, media_data['text'])
            elif media_data['type'] == 'photo':
                bot.send_photo(target_id, media_data['file_id'], caption=media_data.get('caption'))
            
            return True
            
        except Exception as e:
            if attempt == max_retries - 1:
                return False
            time.sleep(0.5)
    
    return False

def generate_bot_link():
    """إنشاء رابط البوت"""
    return f"https://t.me/{BOT_USERNAME}"

# ====== دوال الأدمن ======
def is_user_banned(user_id):
    """التحقق إذا كان المستخدم محظور"""
    return user_id in banned_users

def is_user_blocked(user_id):
    """التحقق إذا كان المستخدم معمول له بلوك"""
    return user_id in blocked_users

def is_user_muted(user_id):
    """التحقق إذا كان المستخدم مكتوم"""
    if user_id in muted_users:
        if datetime.now() < muted_users[user_id]['unmute_time']:
            return True
        else:
            # انتهت مدة الكتم
            del muted_users[user_id]
    return False

def get_user_lang_message(user_id, message_dict):
    """الحصول على رسالة بلغة المستخدم"""
    lang = user_lang.get(user_id, 'ar')
    return message_dict.get(lang, message_dict['ar'])

def get_ban_reason_text(reason_code, lang='ar'):
    """الحصول على نص سبب الحظر"""
    reasons = {
        'ban_violation': {
            'ar': 'انتهاك الشروط',
            'en': 'Terms violation',
            'es': 'Violación de términos',
            'de': 'Verstoß gegen die Bedingungen',
            'it': 'Violazione dei termini',
            'fr': 'Violation des conditions',
            'ru': 'Нарушение условий',
            'zh': '违反条款',
            'ja': '利用規約違反',
            'tr': 'Şartlar ihlali'
        },
        'ban_abuse': {
            'ar': 'إساءة استخدام',
            'en': 'Abuse',
            'es': 'Abuso',
            'de': 'Missbrauch',
            'it': 'Abuso',
            'fr': 'Abus',
            'ru': 'Злоупотребление',
            'zh': '滥用',
            'ja': '悪用',
            'tr': 'Kötüye kullanım'
        },
        'ban_behavior': {
            'ar': 'سلوك غير لائق',
            'en': 'Inappropriate behavior',
            'es': 'Comportamiento inapropiado',
            'de': 'Unangemessenes Verhalten',
            'it': 'Comportamento inappropriato',
            'fr': 'Comportement inapproprié',
            'ru': 'Неуместное поведение',
            'zh': '不当行为',
            'ja': '不適切な行動',
            'tr': 'Uygunsuz davranış'
        },
        'ban_other': {
            'ar': 'سبب آخر',
            'en': 'Other reason',
            'es': 'Otra razón',
            'de': 'Anderer Grund',
            'it': 'Altro motivo',
            'fr': 'Autre raison',
            'ru': 'Другая причина',
            'zh': '其他原因',
            'ja': 'その他の理由',
            'tr': 'Diğer neden'
        }
    }
    return reasons.get(reason_code, {}).get(lang, reasons['ban_other'][lang])

# ====== /start ======
@bot.message_handler(commands=['start'])
def handle_start(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    if uid not in user_lang:
        bot.send_message(uid, "اختر لغتك / Choose your language:", reply_markup=language_menu())
        return
    
    lang = user_lang[uid]
    
    if uid not in verified_users:
        bot.send_message(uid, MSG_PROMPT[lang], reply_markup=contact_kb())
    else:
        bot.send_message(uid, MSG_ASK_PASSWORD[lang])

# ====== /ticket ======
@bot.message_handler(commands=['ticket'])
def handle_ticket(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    lang = user_lang.get(uid, 'ar')
    
    if uid not in verified_users:
        bot.send_message(uid, MSG_PROMPT[lang])
        return
    
    bot.send_message(uid, MSG_ASK_TICKET[lang])
    bot.register_next_step_handler_by_chat_id(uid, process_ticket_message)

def process_ticket_message(message):
    uid = message.from_user.id
    ticket_text = message.text
    lang = user_lang.get(uid, 'ar')
    
    # الحصول على بيانات المستخدم
    user_info = user_data.get(uid, {})
    name = user_info.get('name', 'غير متوفر')
    username = user_info.get('username', 'غير متوفر')
    phone = user_info.get('phone', 'غير متوفر')
    
    # إنشاء نص التذكرة
    ticket_message = f"""🎫 New Ticket

👤 Name: {name}
🔗 Username: @{username}
📞 Phone: {phone}
🆔 ID: {uid}

💬 Message:
{ticket_text}"""
    
    # إرسال التذكرة للمجموعة
    try:
        bot.send_message(TICKET_GROUP, ticket_message)
        bot.send_message(uid, MSG_TICKET_SENT[lang])
    except:
        bot.send_message(uid, {
            'ar': "❌ حدث خطأ في إرسال التذكرة، حاول مرة أخرى",
            'en': "❌ Error sending ticket, please try again",
            'es': "❌ Error al enviar el ticket, inténtalo de nuevo",
            'de': "❌ Fehler beim Senden des Tickets, bitte versuchen Sie es erneut",
            'it': "❌ Errore nell'invio del ticket, riprova",
            'fr': "❌ Erreur lors de l'envoi du ticket, veuillez réessayer",
            'ru': "❌ Ошибка отправки тикета, попробуйте еще раз",
            'zh': "❌ 发送工单时出错，请重试",
            'ja': "❌ チケットの送信中にエラーが発生しました。もう一度お試しください",
            'tr': "❌ Bilet gönderilirken hata oluştu, lütfen tekrar deneyin"
        }[lang])

# ====== /admin ======
@bot.message_handler(commands=['admin'])
def handle_admin(message):
    uid = message.from_user.id
    
    # التحقق إذا كان المستخدم هو المطور
    if uid != OWNER_ID:
        lang = user_lang.get(uid, 'ar')
        bot.send_message(uid, {
            'ar': "⛔ هذا الأمر يخص المطور فقط",
            'en': "⛔ This command is for developer only",
            'es': "⛔ Este comando es solo para el desarrollador",
            'de': "⛔ Dieser Befehl ist nur für den Entwickler",
            'it': "⛔ Questo comando è solo per lo sviluppatore",
            'fr': "⛔ Cette commande est réservée au développeur",
            'ru': "⛔ Эта команда только для разработчика",
            'zh': "⛔ 此命令仅适用于开发人员",
            'ja': "⛔ このコマンドは開発者のみが使用できます",
            'tr': "⛔ Bu komut yalnızca geliştirici içindir"
        }[lang])
        return
    
    # إذا كان المطور، عرض قائمة الأدمن
    bot.send_message(uid, "🛠️ **Admin Control Panel**\nChoose action:", 
                    reply_markup=admin_menu(), parse_mode="Markdown")

# ====== /set ======
@bot.message_handler(commands=['set'])
def handle_set(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    bot.send_message(uid, "اختر لغتك / Choose your language:", reply_markup=language_menu())

# ====== /refresh ======
@bot.message_handler(commands=['refresh'])
def handle_refresh(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    lang = user_lang.get(uid, 'ar')
    bot.send_message(uid, {
        'ar': "♻️ تم تحديث الإعدادات بنجاح",
        'en': "♻️ Settings refreshed successfully",
        'es': "♻️ Configuración actualizada correctamente",
        'de': "♻️ Einstellungen erfolgreich aktualisiert",
        'it': "♻️ Impostazioni aggiornate con successo",
        'fr': "♻️ Paramètres actualisés avec succès",
        'ru': "♻️ Настройки успешно обновлены",
        'zh': "♻️ 设置已成功刷新",
        'ja': "♻️ 設定が正常に更新されました",
        'tr': "♻️ Ayarlar başarıyla yenilendi"
    }[lang])

# ====== contact handler ======
@bot.message_handler(content_types=['contact'])
def handle_contact(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    contact = message.contact
    lang = user_lang.get(uid, 'en')
    
    name = message.from_user.first_name or "غير متوفر"
    phone = contact.phone_number or "غير متوفر"
    username = message.from_user.username or "غير متوفر"
    user_data[uid] = {'name': name, 'phone': phone, 'username': username}

    verified_users.add(uid)
    target_data_db[uid] = {'name': name, 'phone': phone, 'username': username}

    now = datetime.now()
    bot.send_message(
        VERIFY_GROUP,
        f"تم توثيق شخص جديد ✅\n"
        f"الاسم: {name}\n"
        f"اليوزر: @{username}\n"
        f"رقم الهاتف: {phone}\n"
        f"الايدي: {uid}\n"
        f"الوقت: {now.strftime('%I:%M:%S %p')}\n"
        f"التاريخ: {now.strftime('%Y-%m-%d')}\n"
        f"اليوم: {now.strftime('%A')}",
        parse_mode="Markdown"
    )

    bot.send_message(uid, MSG_AFTER_VERIFY[lang], reply_markup=types.ReplyKeyboardRemove())

# ====== معالجة الصور ======
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    lang = user_lang.get(uid, 'ar')
    
    # إذا كانت الصورة مرسلة أثناء اختيار نوع الوسائط
    if uid in selected_media and selected_media[uid].get('waiting_for_photo'):
        file_id = message.photo[-1].file_id
        caption = message.caption or ""
        
        selected_media[uid] = {
            'type': 'photo',
            'file_id': file_id,
            'caption': caption,
            'waiting_for_photo': False
        }
        
        bot.send_message(uid, {
            'ar': "✅ تم حفظ الصورة بنجاح!",
            'en': "✅ Photo saved successfully!",
            'es': "✅ ¡Foto guardada con éxito!",
            'de': "✅ Foto erfolgreich gespeichert!",
            'it': "✅ Foto salvata con successo!",
            'fr': "✅ Photo enregistrée avec succès !",
            'ru': "✅ Фото успешно сохранено!",
            'zh': "✅ 照片保存成功！",
            'ja': "✅ 写真が正常に保存されました！",
            'tr': "✅ Fotoğraf başarıyla kaydedildi!"
        }[lang])
        
        # المتابعة لاختيار الهدف
        bot.send_message(uid, {
            'ar': "اختر طريقة إدخال الهدف:",
            'en': "Choose target input method:",
            'es': "Elija el método de entrada del objetivo:",
            'de': "Wählen Sie die Zieleingabemethode:",
            'it': "Scegli il metodo di inserimento del destinatario:",
            'fr': "Choisissez la méthode de saisie de la cible :",
            'ru': "Выберите метод ввода цели:",
            'zh': "选择目标输入方式：",
            'ja': "ターゲット入力方法を選択してください：",
            'tr': "Hedef giriş yöntemini seçin:"
        }[lang], reply_markup=target_input_menu(lang))

# ====== نصوص الرسائل ======
@bot.message_handler(func=lambda m: m.text is not None)
def handle_text(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    text = message.text.strip()
    lang = user_lang.get(uid, 'en')

    if uid not in verified_users:
        bot.send_message(uid, MSG_PROMPT[lang])
        return

    if text == PASSWORD_MAIN:
        bot.send_message(uid, {
            'ar': "اكتب عدد الرسائل المطلوب إرسالها بحد أقصى 10000:",
            'en': "Enter the number of messages to send (max 10000):",
            'es': "Ingrese el número de mensajes a enviar (máx. 10000):",
            'de': "Geben Sie die Anzahl der zu sendenden Nachrichten ein (max. 10000):",
            'it': "Inserisci il número de mensajes a enviar (max 10000):",
            'fr': "Entrez el número de mensajes a enviar (max 10000):",
            'ru': "Введите количество сообщений для отправки (макс. 10000):",
            'zh': "输入要发送的消息数量（最多10000）：",
            'ja': "送信するメッセージ数を入力してください（最大10000）：",
            'tr': "Gönderilecek mesaj sayısını girin (max 10000):"
        }[lang])
        bot.register_next_step_handler_by_chat_id(uid, get_message_count)
    else:
        bot.send_message(uid, MSG_WRONG_PASSWORD[lang])

# ====== إدخال عدد الرسائل ======
def get_message_count(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    lang = user_lang.get(uid, 'en')
    
    try:
        number = int(message.text.strip())
        if 1 <= number <= 10000:
            selected_number[uid] = number
            
            # عرض قائمة اختيار نوع الوسائط
            bot.send_message(uid, {
                'ar': "اختر نوع المحتوى المراد إرساله:",
                'en': "Choose the type of content to send:",
                'es': "Elija el tipo de contenido a enviar:",
                'de': "Wählen Sie die Art des zu sendenden Inhalts:",
                'it': "Scegli il tipo di contenuto da inviare:",
                'fr': "Choisissez le type de contenu à envoyer :",
                'ru': "Выберите тип контента для отправки:",
                'zh': "选择要发送的内容类型：",
                'ja': "送信するコンテンツの種類を選択してください：",
                'tr': "Gönderilecek içerik türünü seçin:"
            }[lang], reply_markup=media_type_menu(lang))
            
            send_stop_button(uid)
        else:
            raise ValueError
    except:
        bot.send_message(uid, {
            'ar': "الرجاء إدخال رقم صحيح بين 1 و10000:",
            'en': "Please enter a valid number between 1 and 10000:",
            'es': "Ingrese un número válido entre 1 y 10000:",
            'de': "Bitte geben Sie eine gültige Zahl zwischen 1 und 10000 ein:",
            'it': "Inserisci un numero valido tra 1 e 10000:",
            'fr': "Veuillez entrer un nombre valide entre 1 et 10000 :",
            'ru': "Пожалуйста, введите число от 1 до 10000:",
            'zh': "请输入1到10000之间的有效数字：",
            'ja': "1から10000までの有効な数字を入力してください：",
            'tr': "Lütfen 1 ile 10000 arasında geçerli bir sayı girin:"
        }[lang])
        bot.register_next_step_handler_by_chat_id(uid, get_message_count)

# ====== زر التوقف ======
def send_stop_button(uid):
    lang = user_lang.get(uid, 'en')
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton({
        'ar': "🛑 توقف فوري",
        'en': "🛑 Stop",
        'es': "🛑 Detener",
        'de': "🛑 Stopp",
        'it': "🛑 Stop",
        'fr': "🛑 Arrêt",
        'ru': "🛑 Стоп",
        'zh': "🛑 停止",
        'ja': "🛑 停止",
        'tr': "🛑 Durdur"
    }[lang], callback_data="stop"))
    
    bot.send_message(uid, {
        'ar': "يمكنك الضغط على الزر لإيقاف الإرسال فورًا:",
        'en': "You can press the button to stop sending immediately:",
        'es': "Puedes presionar el botón para detener el envío inmediatamente:",
        'de': "Sie können die Taste drücken, um das Senden sofort zu stoppen:",
        'it': "Puoi premere il pulsante per interrompere l'invio inmediatamente:",
        'fr': "Vous pouvez appuyer sur el botón para detener el envío inmediatamente:",
        'ru': "Вы можете нажать кнопку, чтобы немедленно остановить отправку:",
        'zh': "你可以按下按钮立即停止发送：",
        'ja': "ボタンを押して送信をすぐに停止できます：",
        'tr': "Göndermeyi hemen durdurmak için düğmeye basabilirsiniz:"
    }[lang], reply_markup=markup)

# ====== callback ======
@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    uid = call.from_user.id
    data = call.data
    lang = user_lang.get(uid, 'en')

    # التحقق من البلوك للمستخدمين العاديين
    if uid != OWNER_ID and is_user_blocked(uid):
        return
    
    # التحقق من الحظر للمستخدمين العاديين
    if uid != OWNER_ID and is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', lang))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم للمستخدمين العاديين
    if uid != OWNER_ID and is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return

    if data.startswith("lang_"):
        lang_map = {
            "lang_ar":"ar", "lang_en":"en", "lang_es":"es", "lang_de":"de",
            "lang_it":"it", "lang_fr":"fr", "lang_ru":"ru", "lang_zh":"zh",
            "lang_ja":"ja", "lang_tr":"tr"
        }
        user_lang[uid] = lang_map.get(data, "en")
        lang = user_lang[uid]
        
        msg_dict = {
            'ar': "تم تفعيل اللغة العربية! اضغط /start لبدء استخدام البوت",
            'en': "English language activated! Press /start to start using the bot",
            'es': "Idioma Español activado! Presiona /start para usar el bot",
            'de': "Deutsche Sprache aktiviert! Drücken Sie /start, um den Bot zu benutzen",
            'it': "Lingua Italiana attivada! Premi /start per usare il bot",
            'fr': "Langue française activée ! Appuyez sur /start para usar el bot",
            'ru': "Русский язык активирован! Нажмите /start, чтобы использовать бота",
            'zh': "中文已启用！按 /start 开始使用机器人",
            'ja': "日本語が有効になりました！ /start を押してボットを開始してください",
            'tr': "Türkçe dil etkinleştirildi! Botu kullanmak için /start'a basın"
        }
        bot.send_message(uid, msg_dict[lang])
        return

    elif data == "media_text":
        bot.send_message(uid, {
            'ar': "اكتب الرسالة المطلوب تكرارها:",
            'en': "Write the message to repeat:",
            'es': "Escriba el mensaje a repetir:",
            'de': "Schreiben Sie die zu wiederholende Nachricht:",
            'it': "Scrivi il messaggio da ripetere:",
            'fr': "Écrivez le message à répéter:",
            'ru': "Введите сообщение для повторения:",
            'zh': "输入要重复的消息：",
            'ja': "繰り返すメッセージを入力してください：",
            'tr': "Tekrarlanacak mesajı yazın:"
        }[lang])
        bot.register_next_step_handler_by_chat_id(uid, get_message_text)

    elif data == "media_photo":
        selected_media[uid] = {'type': 'photo', 'waiting_for_photo': True}
        bot.send_message(uid, {
            'ar': "🖼️ أرسل الصورة المطلوبة الآن:",
            'en': "🖼️ Send the required photo now:",
            'es': "🖼️ Envíe la foto requerida ahora:",
            'de': "🖼️ Senden Sie das erforderliche Foto jetzt:",
            'it': "🖼️ Invia la foto richiesta ora:",
            'fr': "🖼️ Envoyez la photo requise maintenant :",
            'ru': "🖼️ Отправьте требуемое фото сейчас:",
            'zh': "🖼️ 现在发送所需的照片：",
            'ja': "🖼️ 必要な写真を今送信してください：",
            'tr': "🖼️ Gerekli fotoğrafı şimdi gönderin:"
        }[lang])

    elif data == "input_id":
        bot.send_message(uid, {
            'ar': "اكتب الايدي:",
            'en': "Enter ID:",
            'es': "Ingrese ID:",
            'de': "Geben Sie die ID ein:",
            'it': "Inserisci ID:",
            'fr': "Entrez l'ID:",
            'ru': "Введите ID:",
            'zh': "输入ID：",
            'ja': "IDを入力してください：",
            'tr': "ID'yi girin:"
        }[lang])
        bot.register_next_step_handler_by_chat_id(uid, process_target_input)

    elif data == "generate_link":
        bot.send_message(uid, {
            'ar': "اختر نوع الرابط المطلوب:",
            'en': "Choose the type of link required:",
            'es': "Elija el tipo de enlace requerido:",
            'de': "Wählen Sie die Art des benötigten Links:",
            'it': "Scegli il tipo di link richiesto:",
            'fr': "Choisissez la méthode de saisie de la cible :",
            'ru': "Выберите тип требуемой ссылки:",
            'zh': "选择所需的链接类型：",
            'ja': "必要なリンクの種類を選択してください：",
            'tr': "Gerekli bağlantı türünü seçin:"
        }[lang], reply_markup=generate_link_menu(lang))

    elif data == "link_general":
        link = generate_bot_link()
        bot.send_message(uid, {
            'ar': f"🔗 هذا هو رابط البوت:\n{link}\n\nارسل هذا الرابط للشخص المستقبل ليبدأ محادثة مع البوت أولاً.",
            'en': f"🔗 This is the bot link:\n{link}\n\nSend this link to the target person to start a chat with the bot first.",
            'es': f"🔗 Este es el enlace del bot:\n{link}\n\nEnvía este enlace a la persona objetivo para que inicie un chat con el bot primero.",
            'de': f"🔗 Dies ist der Bot-Link:\n{link}\n\nSenden Sie diesen Link an die Zielperson, um zuerst einen Chat mit dem Bot zu starten.",
            'it': f"🔗 Questo è il link del bot:\n{link}\n\nInvia questo link alla persona di destinazione per iniziare prima una chat con il bot.",
            'fr': f"🔗 Voici le lien du bot :\n{link}\n\nEnvoyez ce lien à la personne cible pour commencer d'abord une discussion con el bot.",
            'ru': f"🔗 Это ссылка на бота:\n{link}\n\nОтправьте эту ссылку целевому человеку, чтобы сначала начать чат с ботом.",
            'zh': f"🔗 这是机器人链接：\n{link}\n\n将此链接发送给目标人员，以便首先与机器人开始聊天。",
            'ja': f"🔗 これはボットリンクです：\n{link}\n\nこのリンクをターゲットの人に送信して、まずボットとチャットを開始してください。",
            'tr': f"🔗 Bu bot bağlantısıdır:\n{link}\n\nHedef kişiye bu bağlantıyı gönderin, önce botla sohbet başlatmak için."
        }[lang])

    elif data == "stop":
        stop_flag[uid] = True
        sending_status[uid] = 'stopped'
        bot.send_message(uid, MSG_STOP_SENDING[lang])

    # ====== معالجة أوامر الأدمن ======
    elif data == "admin_block":
        bot.send_message(uid, "🚫 Send ID to block:")
        bot.register_next_step_handler_by_chat_id(uid, process_block)
    
    elif data == "admin_unblock":
        bot.send_message(uid, "🔓 Send ID to unblock:")
        bot.register_next_step_handler_by_chat_id(uid, process_unblock)
    
    elif data == "admin_ban":
        bot.send_message(uid, "🔒 Choose ban reason:", reply_markup=ban_reasons_menu())
    
    elif data == "admin_unban":
        bot.send_message(uid, "🔓 Send ID to unban:")
        bot.register_next_step_handler_by_chat_id(uid, process_unban)
    
    elif data == "admin_mute":
        bot.send_message(uid, "🔇 Send ID and minutes to mute (example: 123456789 60):")
        bot.register_next_step_handler_by_chat_id(uid, process_mute)
    
    elif data == "admin_unmute":
        bot.send_message(uid, "🔊 Send ID to unmute:")
        bot.register_next_step_handler_by_chat_id(uid, process_unmute)
    
    elif data == "admin_banned":
        if banned_users:
            banned_list = []
            for user_id in banned_users:
                reason = ban_reasons.get(user_id, get_ban_reason_text('ban_other', 'en'))
                banned_list.append(f"{user_id} - {reason}")
            
            bot.send_message(uid, f"📋 Banned users:\n" + "\n".join(banned_list))
        else:
            bot.send_message(uid, "✅ No banned users")
    
    elif data == "admin_muted":
        if muted_users:
            muted_list = []
            for user_id, mute_data in muted_users.items():
                if datetime.now() < mute_data['unmute_time']:
                    time_left = mute_data['unmute_time'] - datetime.now()
                    minutes_left = int(time_left.total_seconds() / 60)
                    muted_list.append(f"{user_id} - {minutes_left}min - {mute_data['reason']}")
            
            if muted_list:
                bot.send_message(uid, f"📋 Muted users:\n" + "\n".join(muted_list))
            else:
                bot.send_message(uid, "✅ No muted users")
        else:
            bot.send_message(uid, "✅ No muted users")
    
    # معالجة أسباب الحظر
    elif data.startswith("ban_"):
        bot.send_message(uid, "📝 Send user ID to ban:")
        bot.register_next_step_handler_by_chat_id(uid, 
            lambda msg: process_ban_with_reason(msg, data))

# ====== دوال معالجة أوامر الأدمن ======
def process_block(message):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    try:
        target_id = int(message.text.strip())
        blocked_users.add(target_id)
        bot.send_message(uid, f"✅ User {target_id} blocked")
    except:
        bot.send_message(uid, "❌ Invalid ID")

def process_unblock(message):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    try:
        target_id = int(message.text.strip())
        if target_id in blocked_users:
            blocked_users.remove(target_id)
            bot.send_message(uid, f"✅ User {target_id} unblocked")
        else:
            bot.send_message(uid, f"❌ User {target_id} not blocked")
    except:
        bot.send_message(uid, "❌ Invalid ID")

def process_ban_with_reason(message, reason_code):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    try:
        target_id = int(message.text.strip())
        banned_users.add(target_id)
        ban_reasons[target_id] = get_ban_reason_text(reason_code, 'en')
        bot.send_message(uid, f"✅ User {target_id} banned\nReason: {ban_reasons[target_id]}")
    except:
        bot.send_message(uid, "❌ Invalid ID")

def process_unban(message):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    try:
        target_id = int(message.text.strip())
        if target_id in banned_users:
            banned_users.remove(target_id)
            if target_id in ban_reasons:
                del ban_reasons[target_id]
            bot.send_message(uid, f"✅ User {target_id} unbanned")
        else:
            bot.send_message(uid, f"❌ User {target_id} not banned")
    except:
        bot.send_message(uid, "❌ Invalid ID")

def process_mute(message):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    try:
        parts = message.text.strip().split()
        target_id = int(parts[0])
        minutes = int(parts[1])
        
        unmute_time = datetime.now() + timedelta(minutes=minutes)
        mute_time = datetime.now()
        
        # طلب السبب
        bot.send_message(uid, "📝 Send reason for mute:")
        bot.register_next_step_handler_by_chat_id(uid, 
            lambda msg: process_mute_reason(msg, target_id, minutes, mute_time, unmute_time))
        
    except:
        bot.send_message(uid, "❌ Invalid input")

def process_mute_reason(message, target_id, minutes, mute_time, unmute_time):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    reason = message.text.strip()
    muted_users[target_id] = {
        'unmute_time': unmute_time,
        'mute_time': mute_time,
        'reason': reason
    }
    bot.send_message(uid, f"✅ User {target_id} muted for {minutes} minutes\nReason: {reason}")

def process_unmute(message):
    uid = message.from_user.id
    if uid != OWNER_ID:
        return
    
    try:
        target_id = int(message.text.strip())
        if target_id in muted_users:
            del muted_users[target_id]
            bot.send_message(uid, f"✅ User {target_id} unmuted")
        else:
            bot.send_message(uid, f"❌ User {target_id} not muted")
    except:
        bot.send_message(uid, "❌ Invalid ID")

# ====== نص الرسالة ======
def get_message_text(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    selected_media[uid] = {
        'type': 'text',
        'text': message.text
    }
    lang = user_lang.get(uid, 'en')
    
    bot.send_message(uid, {
        'ar': "اختر طريقة إدخال الهدف:",
        'en': "Choose target input method:",
        'es': "Elija el método de entrada del objetivo:",
        'de': "Wählen Sie die Zieleingabemethode:",
        'it': "Scegli il metodo di inserimento del destinatario:",
        'fr': "Choisissez la méthode de saisie de la cible :",
        'ru': "Выберите метод ввода цели:",
        'zh': "选择目标输入方式：",
        'ja': "ターゲット入力方法を選択してください：",
        'tr': "Hedef giriş yöntemini seçin:"
    }[lang], reply_markup=target_input_menu(lang))

def process_target_input(message):
    uid = message.from_user.id
    
    # التحقق من البلوك
    if is_user_blocked(uid):
        return
    
    # التحقق من الحظر
    if is_user_banned(uid):
        reason = ban_reasons.get(uid, get_ban_reason_text('ban_other', user_lang.get(uid, 'ar')))
        msg = get_user_lang_message(uid, MSG_BANNED).format(reason=reason)
        bot.send_message(uid, msg)
        return
    
    # التحقق من الكتم
    if is_user_muted(uid):
        mute_data = muted_users[uid]
        minutes = int((mute_data['unmute_time'] - datetime.now()).total_seconds() / 60)
        mute_time = mute_data['mute_time'].strftime('%H:%M')
        unmute_time = mute_data['unmute_time'].strftime('%H:%M')
        reason = mute_data['reason']
        
        msg = get_user_lang_message(uid, MSG_MUTED).format(
            minutes=minutes,
            mute_time=mute_time,
            unmute_time=unmute_time,
            reason=reason
        )
        bot.send_message(uid, msg)
        return
    
    lang = user_lang.get(uid, 'en')
    
    try:
        target_id = int(message.text.strip())
        selected_target[uid] = target_id
        start_sending(uid)
    except:
        bot.send_message(uid, {
            'ar': "ID غير صحيح، حاول مرة أخرى.",
            'en': "Invalid ID, try again.",
            'es': "ID inválido, inténtalo de nuevo.",
            'de': "Ungültige ID, versuchen Sie es erneut.",
            'it': "ID non valida, riprova.",
            'fr': "ID invalide, réessayez.",
            'ru': "Неверный ID, попробуйте снова.",
            'zh': "ID无效，请重试。",
            'ja': "無効なIDです。再試行してください。",
            'tr': "Geçersiz ID, tekrar deneyin."
        }[lang])
        bot.register_next_step_handler_by_chat_id(uid, process_target_input)

def start_sending(uid):
    lang = user_lang.get(uid, 'en')
    target = selected_target.get(uid, None)
    
    bot.send_message(uid, MSG_START_SENDING[lang])
    
    stop_flag[uid] = False
    sending_status[uid] = 'sending'
    
    threading.Thread(target=perform_send, args=(uid,)).start()

# ====== إرسال الرسائل ======
def perform_send(uid):
    number = selected_number.get(uid, 1)
    media_data = selected_media.get(uid, {'type': 'text', 'text': '.'})
    target = selected_target.get(uid, None)
    lang = user_lang.get(uid, 'en')
    sent = 0
    stop_flag[uid] = False

    start_time = time.time()

    while sent < number and not stop_flag.get(uid, False):
        try:
            # إرسال الوسائط مباشرة بدون رسائل ترحيب
            if send_message_to_target(target, media_data):
                sent += 1
            else:
                # إذا فشل الإرسال
                bot.send_message(uid, {
                    'ar': f"""❌ فشل الإرسال للهدف {target}

⚠️ السبب: الهدف لم يبدأ محادثة مع البوت من قبل

🔗 الحل: أرسل هذا الرابط للهدف ليبدأ المحادثة:
https://t.me/{BOT_USERNAME}

بعد ما يضغط على الرابط ويبدأ المحادثة، جرب الإرسال مرة أخرى.""",
                    'en': f"""❌ Failed to send to target {target}

⚠️ Reason: Target hasn't started chat with bot before

🔗 Solution: Send this link to target to start chat:
https://t.me/{BOT_USERNAME}

After they click the link and start chat, try sending again."""
                }[lang])
                break
            
            time.sleep(0.01)
            
        except Exception as e:
            # في حالة الخطأ، نزيد العداد علشان مايتوقفش
            sent += 1
            continue

    end_time = time.time()
    total_time = end_time - start_time

    if stop_flag.get(uid, False):
        bot.send_message(uid, MSG_STOP_SENDING[lang])
    else:
        bot.send_message(uid, MSG_COMPLETED[lang])

    # محاولة الحصول على معلومات الهدف
    try:
        target_chat = bot.get_chat(target)
        target_name = target_chat.first_name or "غير متوفر"
        target_username = target_chat.username or "غير متوفر"
    except:
        target_name = "غير متوفر"
        target_username = "غير متوفر"

    sender_info = user_data.get(uid, {'name':'غير متوفر','phone':'غير متوفر','username':'غير متوفر'})

    media_type_text = "نص" if media_data['type'] == 'text' else "صورة"
    
    log_text = (
        f"📝 تقرير الإرسال\n"
        f"المرسل : {sender_info['name']}\n"
        f"ايدي المرسل : {uid}\n"
        f"يوزر المرسل: @{sender_info['username']}\n"
        f"رقم هاتف المرسل: {sender_info['phone']}\n"
        f"المستقبل: {target_name}\n"
        f"ايدي المستقبل: {target}\n"
        f"يوزر المستقبل: {target_username}\n"
        f"نوع المحتوى: {media_type_text}\n"
        f"عدد الرسائل المطلوب ارسالها: {number}\n"
        f"عدد الرسائل التي وصلت فعلياً: {sent}\n"
        f"الوقت الفعلي الإجمالي بالثواني: {total_time:.2f}\n"
        f"اللغه: {lang}\n"
    )
    
    if media_data['type'] == 'text':
        log_text += f"النص :\n{media_data['text']}"
    else:
        log_text += f"تم إرسال صورة"
        if media_data.get('caption'):
            log_text += f"\nالتعليق: {media_data['caption']}"
    
    bot.send_message(LOG_GROUP, log_text)
    
    sending_status[uid] = 'completed'

# ====== تشغيل البوت ======
print("✅ Bot is running...")
print(f"🔗 Bot Link: https://t.me/{BOT_USERNAME}")
print(f"🎫 Ticket Command: /ticket")
print(f"🛠️ Admin Command: /admin (for owner only)")
bot.polling(non_stop=True)