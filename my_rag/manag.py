from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama.llms import OllamaLLM
from langchain_core.prompts import ChatPromptTemplate
import re

# ИСПОЛЬЗУЕМ СУЩЕСТВУЮЩИЕ ФУНКЦИИ ПРОЕКТА
from ostis_manager import (
    find_node_in_ostis, 
    extract_data_from_ostis
)

class MyRAGManager:
    """Ваш RAG менеджер - автоматический поиск в OSTIS"""
    
    def __init__(self):
        # Векторная БД
        self.embeddings = OllamaEmbeddings(model="mxbai-embed-large:335m")
        self.vector_store = Chroma(
            collection_name="my_rag_documents",
            persist_directory="./my_rag_db",
            embedding_function=self.embeddings
        )
        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})
        
        # LLM цепочка (ВАША ЛОГИКА)
        self.model = OllamaLLM(model="llama3.2:3b")
        self.chain = self._create_chain()
        
        # Известные узлы проекта
        self.known_nodes = {
            # Основные понятия
            "сон": "nrel_sleep",
            "спать": "nrel_sleep",
            "ночной сон": "nrel_sleep",
            "отдых": "nrel_sleep",
            
            "гигиена": "personal_hyg",
            "личная гигиена": "personal_hyg",
            "чистота": "personal_hyg",
            "уход": "personal_hyg",
            
            "питание": "nrel_nutrition", 
            "еда": "nrel_nutrition",
            "пища": "nrel_nutrition",
            "диета": "nrel_nutrition",
            
            "активность": "physical_activity",
            "физическая активность": "physical_activity",
            "спорт": "physical_activity",
            "упражнения": "physical_activity",
            "тренировка": "physical_activity",
            
            # Дополнительные
            "здоровье": "здоровье",
            "благополучие": "здоровье",
            
            "привычки": "nrel_avoidance_of_bad_habits",
            "вредные привычки": "nrel_avoidance_of_bad_habits",
            "курение": "nrel_avoidance_of_bad_habits",
            "алкоголь": "nrel_avoidance_of_bad_habits",
            
            "гидратация": "nrel_hydration",
            "вода": "nrel_hydration",
            "питье": "nrel_hydration",
            "пить воду": "nrel_hydration",
            
            "психическое здоровье": "mental_health",
            "психология": "mental_health",
            "ментальное здоровье": "mental_health",
            
            "рекомендация по питанию": "food_recomend",
            "советы по питанию": "food_recomend",
            "правильное питание": "food_recomend"
        }
    
    def _create_chain(self):
        """Создание цепочки - ВАША ЛОГИКА"""
        template = """
        Отвечай ТОЛЬКО на основе предоставленной информации. НЕ добавляй свои знания.

        Информация из базы знаний:
        {context}

        Вопрос: {question}

        Ответ (только на основе информации выше):
        """
        prompt = ChatPromptTemplate.from_template(template)
        return prompt | self.model
    
    def _clean_question(self, question):
        """Очистка вопроса от знаков препинания"""
        # Убираем вопросительные слова в начале
        question = question.lower()
        question = re.sub(r'^(что|как|кто|где|когда|почему|зачем)\s+', '', question)
        
        # Убираем знаки препинания в конце
        question = question.strip('?').strip('!').strip('.').strip()
        
        return question
    
    def _find_node_for_question(self, cleaned_question):
        """Находит подходящий узел OSTIS для вопроса"""
        print(f"🔍 Поиск узла для: '{cleaned_question}'")
        
        # 1. Проверяем точные совпадения с известными узлами
        for russian_name, node_id in self.known_nodes.items():
            if russian_name in cleaned_question:
                print(f"✅ Точное совпадение: '{node_id}' (рус: '{russian_name}')")
                return node_id
        
        # 2. Ищем по ключевым словам
        words = cleaned_question.split()
        stop_words = ["такое", "такая", "такой", "такие", "это", "этого", "этой", "что"]
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        print(f"🔍 Ключевые слова: {keywords}")
        
        # 3. Для каждого ключевого слова проверяем возможные узлы
        for keyword in keywords:
            # Проверяем как есть
            node = find_node_in_ostis(keyword)
            if node:
                print(f"✅ Найден узел по ключевому слову: '{keyword}'")
                return keyword
            
            # Проверяем с префиксом nrel_
            nrel_node_id = f"nrel_{keyword}"
            node = find_node_in_ostis(nrel_node_id)
            if node:
                print(f"✅ Найден узел с префиксом: '{nrel_node_id}'")
                return nrel_node_id
            
            # Проверяем частичные совпадения с известными узлами
            for russian_name, node_id in self.known_nodes.items():
                if keyword in russian_name:
                    print(f"✅ Частичное совпадение: '{node_id}' (ключевое слово: '{keyword}')")
                    return node_id
        
        print("❌ Подходящий узел не найден")
        return None
    
    def _extract_node_to_vector_db(self, node_id):
        """Извлекает узел из OSTIS в векторную БД"""
        print(f"🔄 Извлекаю узел '{node_id}' из OSTIS в RAG...")
        
        node = find_node_in_ostis(node_id)
        if not node:
            print(f"❌ Узел '{node_id}' не найден в OSTIS")
            return None
        
        extracted_data = extract_data_from_ostis(node_id, node)
        if not extracted_data or not extracted_data.get("content"):
            print(f"❌ Не удалось извлечь данные для узла '{node_id}'")
            return None
        
        # Создаем документ
        document = Document(
            page_content=extracted_data["content"],
            metadata=extracted_data["metadata"]
        )
        
        # Добавляем в векторную БД
        self.vector_store.add_documents(documents=[document])
        print(f"✅ Узел '{node_id}' успешно извлечен в RAG")
        
        return document
    
    def ask_with_ostis(self, question):
        """ОСНОВНОЙ МЕТОД: автоматический поиск и ответ"""
        print(f"🤔 Вопрос: {question}")
        
        # 1. Очищаем вопрос
        cleaned_question = self._clean_question(question)
        print(f"🔍 Очищенный вопрос: '{cleaned_question}'")
        
        # 2. Находим подходящий узел для этого вопроса
        target_node_id = self._find_node_for_question(cleaned_question)
        
        if not target_node_id:
            # Если не нашли узел - ищем в БД общий поиск
            print("🔍 Целевой узел не определен, ищу в векторной БД...")
            relevant_docs = self.retriever.invoke(question)
            
            if not relevant_docs:
                # Предлагаем возможные варианты
                suggestions = []
                for russian_name in self.known_nodes.keys():
                    if len(suggestions) < 3:  # Не более 3 предложений
                        suggestions.append(f"• '{russian_name}'")
                
                suggestion_text = "\n".join(suggestions) if suggestions else ""
                return f"❌ Не найдено информации по вопросу: '{question}'\n\n💡 Попробуйте спросить о:\n{suggestion_text}", None
            
            best_doc = relevant_docs[0]
        else:
            print(f"🎯 Целевой узел для вопроса: '{target_node_id}'")
            
            # 3. Проверяем, есть ли уже этот узел в векторной БД
            node_in_db = False
            best_doc = None
            
            # Ищем в БД документы
            relevant_docs = self.retriever.invoke(question)
            
            if relevant_docs:
                # Проверяем, есть ли среди найденных нужный узел
                for doc in relevant_docs:
                    if doc.metadata.get('node_name') == target_node_id:
                        node_in_db = True
                        best_doc = doc
                        print(f"✅ Узел '{target_node_id}' уже есть в векторной БД")
                        break
            
            # 4. Если узла нет в БД - извлекаем из OSTIS
            if not node_in_db:
                print(f"🔄 Узел '{target_node_id}' не найден в БД, извлекаю из OSTIS...")
                best_doc = self._extract_node_to_vector_db(target_node_id)
                
                if not best_doc:
                    # Пробуем найти альтернативный узел
                    print(f"⚠️ Не удалось извлечь '{target_node_id}', ищу альтернативы...")
                    relevant_docs = self.retriever.invoke(question)
                    if relevant_docs:
                        best_doc = relevant_docs[0]
                    else:
                        return f"❌ Не удалось найти информацию по вопросу: '{question}'", None
        
        # 5. Проверяем релевантность документа
        if not best_doc:
            return f"❌ Не удалось получить данные для ответа", None
        
        context = best_doc.page_content
        node_name = best_doc.metadata.get('node_name', 'неизвестный узел')
        source = best_doc.metadata.get('source', 'ostis_kb')
        
        print(f"📄 Использую документ: '{node_name}' (источник: {source})")
        print(f"📖 Контекст: {context[:100]}...")
        
        # 6. Генерируем ответ
        try:
            result = self.chain.invoke({
                "context": context,
                "question": question
            })
            
            # Проверяем качество ответа
            if "не указан" in result.lower() or "нет информации" in result.lower():
                return f"❌ В информации о '{node_name}' нет данных по вашему вопросу.\n💡 Попробуйте уточнить вопрос или добавить информацию через 'Добавить понятие'", None
            
            return result, best_doc.metadata
        except Exception as e:
            print(f"❌ Ошибка генерации ответа: {e}")
            return f"❌ Ошибка генерации ответа: {str(e)}", None
    
    def get_all_documents(self):
        """Получение всех документов"""
        collection = self.vector_store._collection
        results = collection.get()
        
        documents = []
        if results and 'documents' in results:
            for i, doc_content in enumerate(results['documents']):
                metadata = results['metadatas'][i] if i < len(results['metadatas']) else {}
                documents.append({
                    "id": i + 1,
                    "content": doc_content,
                    "metadata": metadata,
                    "preview": doc_content[:100] + "..." if len(doc_content) > 100 else doc_content
                })
        
        return documents
    
    def get_stats(self):
        """Статистика"""
        collection = self.vector_store._collection
        return {
            "total_documents": collection.count(),
            "known_nodes": len(self.known_nodes),
            "vector_db": "./my_rag_db"
        }
    
    def clear_database(self):
        """Очистка базы данных"""
        try:
            self.vector_store.delete_collection()
            # Пересоздаем хранилище
            self.vector_store = Chroma(
                collection_name="my_rag_documents",
                persist_directory="./my_rag_db",
                embedding_function=self.embeddings
            )
            self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})
            return True
        except Exception as e:
            print(f"❌ Ошибка очистки БД: {e}")
            return False

# Глобальный экземпляр
my_rag_manager = MyRAGManager()