from aiogram import F, Router
from aiogram.types import Message, CallbackQuery
from .manag import my_rag_manager

router = Router()

@router.callback_query(F.data == "my_rag_menu")
async def my_rag_menu_callback(callback: CallbackQuery):
    """Callback для кнопки вашего RAG"""
    await callback.message.answer(
        "🧠 *Ваш RAG модуль (автоматический режим)*\n\n"
        "✅ *Просто задавайте вопросы!*\n\n"
        "Система автоматически:\n"
        "1️⃣ Определяет тему вопроса\n"
        "2️⃣ Ищет соответствующий узел в OSTIS\n"
        "3️⃣ Извлекает данные из OSTIS\n"
        "4️⃣ Генерирует ответ\n\n"
        "📝 *Формат вопроса:*\n"
        "`вопрос: ваш вопрос`\n\n"
        "🎯 *Примеры вопросов:*\n"
        "• `вопрос: что такое сон`\n"
        "• `вопрос: что такое личная гигиена`\n"
        "• `вопрос: как правильно питаться`\n"
        "• `вопрос: что такое физическая активность`\n\n"
        "🔧 *Команды:* `/my_rag_db`, `/my_rag_test`, `/my_rag_help`"
    )
    await callback.answer()

@router.message(F.text == "🧠 Мой RAG")
async def my_rag_main_button(message: Message):
    """Обработчик кнопки из основной клавиатуры"""
    await message.answer(
        "🧠 *Ваш RAG модуль*\n\n"
        "Просто задавайте вопросы в формате:\n"
        "`вопрос: ваш вопрос`\n\n"
        "✅ *Система автоматически:*\n"
        "• Найдет нужный узел в OSTIS\n"
        "• Извлечет информацию\n"
        "• Ответит на вопрос\n\n"
        "🎯 *Попробуйте:*\n"
        "`вопрос: что такое сон`\n"
        "`вопрос: что такое личная гигиена`\n"
        "`вопрос: что такое питание`"
    )

@router.message(F.text.lower().startswith('вопрос:'))
async def handle_my_rag_question(message: Message):
    """Обработчик вопросов - автоматический поиск в OSTIS"""
    question = message.text.replace('вопрос:', '').strip()
    
    if not question:
        await message.answer("❌ Введите вопрос после 'вопрос:'")
        return
    
    await message.answer("🤔 *Ищу ответ в базе знаний...*")
    
    # Используем автоматический метод
    answer, metadata = my_rag_manager.ask_with_ostis(question)
    
    response = f"❓ *Вопрос:* {question}\n\n"
    response += f"💡 *Ответ:* {answer}\n\n"
    
    if metadata and metadata.get('node_name'):
        node_name = metadata.get('node_name')
        # Переводим идентификатор в читаемый вид
        readable_name = node_name.replace('nrel_', '').replace('_', ' ')
        response += f"📚 *Источник:* {readable_name}"
    
    await message.answer(response)

@router.message(F.text.lower() == '/my_rag_db')
async def handle_my_rag_db(message: Message):
    """Показать базу данных"""
    documents = my_rag_manager.get_all_documents()
    
    if not documents:
        await message.answer(
            "📭 *Ваша RAG база пуста*\n\n"
            "🔄 *Как наполнить базу:*\n"
            "1. Задайте вопрос в формате:\n"
            "   `вопрос: что такое сон`\n"
            "2. Система автоматически извлечет данные из OSTIS!\n\n"
            "🎯 *Готовые примеры:*\n"
            "• `вопрос: что такое сон`\n"
            "• `вопрос: что такое гигиена`\n"
            "• `вопрос: что такое питание`"
        )
        return
    
    response = "📚 *Содержимое вашей RAG базы:*\n\n"
    
    for doc in documents:
        if isinstance(doc, dict):
            node_name = doc.get('metadata', {}).get('node_name', 'Неизвестный узел')
            readable_name = node_name.replace('nrel_', '').replace('_', ' ')
            
            response += f"*{doc.get('id', '?')}. {readable_name}*\n"
            preview = doc.get('preview', 'Нет описания')
            response += f"```{preview}```\n\n"
    
    stats = my_rag_manager.get_stats()
    response += f"📊 *Статистика:* {stats['total_documents']} документов"
    
    await message.answer(response)

@router.message(F.text.lower() == '/my_rag_test')
async def handle_my_rag_test(message: Message):
    """Тест работы системы"""
    test_cases = [
        ("сон", "nrel_sleep"),
        ("личная гигиена", "personal_hyg"),
        ("питание", "nrel_nutrition"),
        ("физическая активность", "physical_activity"),
        ("вредные привычки", "nrel_avoidance_of_bad_habits")
    ]
    
    response = "🧪 *Тестирование RAG системы:*\n\n"
    
    for russian_name, expected_node in test_cases:
        test_question = f"что такое {russian_name}"
        answer, metadata = my_rag_manager.ask_with_ostis(test_question)
        
        if metadata and metadata.get('node_name') == expected_node:
            status = "✅"
            details = f"найден узел '{expected_node}'"
        elif "нет информации" in answer.lower() or "не указан" in answer.lower():
            status = "⚠️"
            details = "информация не найдена"
        else:
            status = "❌"
            details = "ошибка поиска"
        
        response += f"{status} *{russian_name}* - {details}\n"
    
    response += "\n💡 *Совет:* Добавьте недостающие понятия через 'Добавить понятие'"
    
    await message.answer(response)

@router.message(F.text.lower() == '/my_rag_clear')
async def handle_my_rag_clear(message: Message):
    """Очистка базы данных"""
    confirm_keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Да, очистить", "callback_data": "rag_clear_confirm"},
            {"text": "❌ Нет, отмена", "callback_data": "rag_clear_cancel"}
        ]]
    }
    
    await message.answer(
        "⚠️ *ВНИМАНИЕ!* Вы уверены что хотите очистить базу данных RAG?\n\n"
        "Это удалит все извлеченные данные из OSTIS.\n"
        "После очистки нужно будет заново задавать вопросы.",
        reply_markup=confirm_keyboard
    )

@router.callback_query(F.data == "rag_clear_confirm")
async def rag_clear_confirm(callback: CallbackQuery):
    """Подтверждение очистки"""
    success = my_rag_manager.clear_database()
    
    if success:
        await callback.message.answer("✅ База данных RAG успешно очищена!")
    else:
        await callback.message.answer("❌ Не удалось очистить базу данных")
    
    await callback.answer()

@router.callback_query(F.data == "rag_clear_cancel")
async def rag_clear_cancel(callback: CallbackQuery):
    """Отмена очистки"""
    await callback.message.answer("❌ Очистка базы данных отменена")
    await callback.answer()

@router.message(F.text.lower() == '/my_rag_help')
async def handle_my_rag_help(message: Message):
    """Помощь"""
    await message.answer(
        "🆘 *Помощь по RAG модулю*\n\n"
        "🚀 *Как использовать:*\n"
        "1. Нажмите '🧠 Мой RAG'\n"  
        "2. Задайте вопрос: `вопрос: ваш вопрос`\n"
        "3. Система все сделает автоматически!\n\n"
        "🎯 *Примеры вопросов:*\n"
        "• `вопрос: что такое сон`\n"
        "• `вопрос: что такое личная гигиена`\n"
        "• `вопрос: как правильно питаться`\n"
        "• `вопрос: что такое физическая активность`\n\n"
        "⚡ *Команды:*\n"
        "• `вопрос: ...` - задать вопрос\n"
        "• `/my_rag_db` - показать базу\n"
        "• `/my_rag_test` - тест системы\n"
        "• `/my_rag_clear` - очистить базу\n"
        "• `/my_rag_help` - эта справка\n\n"
        "🔧 *Технически:*\n"
        "• Данные хранятся в OSTIS\n"
        "• RAG автоматически извлекает их\n"
        "• Поиск идет по векторной БД\n"
        "• Ответ генерирует LLM"
    )

@router.message(F.text.lower().startswith('/my_rag_add'))
async def handle_my_rag_add(message: Message):
    """Быстрое добавление документа (для теста)"""
    parts = message.text.replace('/my_rag_add', '').strip().split(maxsplit=1)
    
    if len(parts) < 2:
        await message.answer("❌ Формат: `/my_rag_add название текст`")
        return
    
    node_name, text = parts[0], parts[1]
    
    # Создаем простой документ
    document = {
        "page_content": text,
        "metadata": {
            "node_name": node_name,
            "source": "manual_add",
            "type": "test_document"
        }
    }
    
    from langchain_core.documents import Document as LC_Document
    doc = LC_Document(
        page_content=document["page_content"],
        metadata=document["metadata"]
    )
    
    my_rag_manager.vector_store.add_documents(documents=[doc])
    await message.answer(f"✅ Документ '{node_name}' добавлен в RAG базу")