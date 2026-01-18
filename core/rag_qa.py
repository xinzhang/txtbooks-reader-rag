"""RAG Question Answering service."""

import os
from typing import List, Optional
from litellm import completion

from models.rag import RAGConfig, ChatMessage, RetrievalResult
from core.vector_store import VectorStore
from utils.logger import setup_logger

logger = setup_logger(__name__)


class RAGQAService:
    """Service for answering questions using RAG."""

    def __init__(self, vector_store: VectorStore, config: RAGConfig = None):
        """Initialize RAG QA service.

        Args:
            vector_store: Vector store for retrieving chunks
            config: RAG configuration
        """
        self.vector_store = vector_store
        self.config = config or RAGConfig()
        self.llm_model = self.config.llm_model

        # Check for API key
        if not os.getenv("OPENAI_API_KEY"):
            logger.warning("OPENAI_API_KEY not found in environment")

        logger.info(f"Initialized RAG QA service with model: {self.llm_model}")

    def answer_question(
        self,
        book_id: str,
        question: str,
        chat_history: List[ChatMessage] = None
    ) -> dict:
        """
        Answer a question using RAG.

        Args:
            book_id: Book ID to search within
            question: User's question
            chat_history: Previous conversation history

        Returns:
            Dictionary with:
                - answer: Generated answer
                - sources: List of source chunks used
                - query: Original question
        """
        try:
            logger.info(f"Processing question for book {book_id}: {question}")

            # Step 1: Retrieve relevant chunks
            results = self.vector_store.search(
                book_id=book_id,
                query=question,
                top_k=self.config.top_k,
                threshold=self.config.similarity_threshold
            )

            if not results:
                return {
                    "answer": "抱歉，我沒有在書中找到相關的資訊來回答這個問題。請嘗試重新表述您的問題。",
                    "sources": [],
                    "query": question
                }

            logger.info(f"Retrieved {len(results)} relevant chunks")

            # Step 2: Build context from chunks
            context = self._build_context(results)

            # Step 3: Build prompt with context and history
            prompt = self._build_prompt(question, context, chat_history or [])

            # Step 4: Generate answer with LLM
            answer = self._generate_answer(prompt)

            # Step 5: Extract source information
            sources = self._extract_sources(results)

            logger.info(f"Generated answer with {len(sources)} sources")

            return {
                "answer": answer,
                "sources": sources,
                "query": question
            }

        except Exception as e:
            logger.error(f"Failed to answer question: {e}")
            return {
                "answer": f"生成答案時出錯：{str(e)}",
                "sources": [],
                "query": question
            }

    def _build_context(self, results: List[RetrievalResult]) -> str:
        """
        Build context string from retrieved chunks.

        Args:
            results: List of retrieval results

        Returns:
            Formatted context string
        """
        context_parts = []

        for i, result in enumerate(results):
            chunk = result.chunk
            similarity = result.similarity

            # Add chapter info if available
            chapter_info = f"【{chunk.chapter}】" if chunk.chapter else ""

            context_parts.append(
                f"[摘錄 {i+1}]{chapter_info} "
                f"(相似度: {similarity:.2f})\n{chunk.text}"
            )

        return "\n\n".join(context_parts)

    def _build_prompt(
        self,
        question: str,
        context: str,
        chat_history: List[ChatMessage]
    ) -> str:
        """
        Build prompt with context and history.

        Args:
            question: User's question
            context: Retrieved context from chunks
            chat_history: Previous conversation

        Returns:
            Complete prompt for LLM
        """
        # Build conversation history
        history_text = ""
        if chat_history:
            # Get last N messages
            recent_history = chat_history[-self.config.max_history:]
            for msg in recent_history:
                if msg.role == "user":
                    history_text += f"用戶: {msg.content}\n"
                else:
                    history_text += f"助手: {msg.content}\n"

        # Build complete prompt
        history_section = f'對話歷史：\n{history_text}\n' if history_text else ''

        prompt = f"""你是一個專業的閱讀助手，幫助用戶理解和回答關於書籍內容的問題。

以下是從書中檢索到的相關摘錄：

{context}

以上是書中的相關內容。

{history_section}
現在請根據以上書籍摘錄回答用戶的問題。請遵循以下要求：
1. 只使用提供的摘錄內容回答問題
2. 如果摘錄中沒有相關資訊，請誠實說明
3. 回答要準確、簡潔、易懂
4. 使用繁體中文
5. 可以引用摘錄中的具體內容來支持你的答案

用戶的問題：{question}

請回答："""

        return prompt

    def _generate_answer(self, prompt: str) -> str:
        """
        Generate answer using LLM.

        Args:
            prompt: Complete prompt

        Returns:
            Generated answer
        """
        try:
            response = completion(
                model=self.llm_model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )

            # Extract answer
            if hasattr(response, 'choices'):
                answer = response.choices[0].message.content
            elif isinstance(response, dict) and 'choices' in response:
                answer = response['choices'][0]['message']['content']
            else:
                answer = str(response)

            logger.debug(f"Generated answer ({len(answer)} chars)")
            return answer.strip()

        except Exception as e:
            logger.error(f"Failed to generate answer: {e}")
            return f"生成答案時出錯：{str(e)}"

    def _extract_sources(self, results: List[RetrievalResult]) -> List[dict]:
        """
        Extract source information from results.

        Args:
            results: List of retrieval results

        Returns:
            List of source dictionaries
        """
        sources = []

        for result in results:
            chunk = result.chunk
            sources.append({
                "chapter": chunk.chapter or "未知章節",
                "chunk_index": chunk.chunk_index,
                "similarity": result.similarity,
                "preview": chunk.text[:100] + "..." if len(chunk.text) > 100 else chunk.text,
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
            })

        return sources
