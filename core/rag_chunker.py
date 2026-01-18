"""Chunking engine for RAG - chapter-aware text splitting."""

import re
from typing import List, Tuple
from pathlib import Path

from models.book import Book
from models.rag import DocumentChunk, RAGConfig
from utils.logger import setup_logger

logger = setup_logger(__name__)


class RAGChunker:
    """Chunk book content using chapter-aware strategy."""

    def __init__(self, config: RAGConfig = None):
        """Initialize chunker.

        Args:
            config: RAG configuration
        """
        self.config = config or RAGConfig()
        self._compile_patterns()

    def _compile_patterns(self):
        """Compile regex patterns for chapter detection."""
        # Chapter patterns (Chinese)
        self.chapter_patterns = [
            # 第X章/回/卷/部/篇/节
            re.compile(r'^[第][0-9一二三四五六七八九十百千万零]+[章节回卷部篇]'),
            # Chapter X
            re.compile(r'^Chapter\s+\d+', re.IGNORECASE),
            # X章
            re.compile(r'^\d+[章章节]'),
        ]

        # Paragraph patterns (Chinese sentence ending)
        self.sentence_endings = re.compile(r'[。！？；\n]')

    def chunk_book(self, book: Book, content: str) -> List[DocumentChunk]:
        """
        Chunk book content using chapter-aware strategy.

        Strategy:
        1. If book has chapter_count, try to split by chapters
        2. If chapter > 2000 chars, split by paragraphs
        3. If no chapters, split by paragraphs directly

        Args:
            book: Book object
            content: Full text content

        Returns:
            List of DocumentChunk objects
        """
        logger.info(f"Chunking book: {book.title}")

        chunks = []

        # Try chapter-based splitting first
        if book.chapter_count:
            logger.info(f"Book has {book.chapter_count} chapters, using chapter-based splitting")
            chapters = self._split_by_chapters(content)
            logger.info(f"Detected {len(chapters)} chapters")

            for chapter_idx, (chapter_name, chapter_text) in enumerate(chapters):
                if len(chapter_text) > self.config.max_chunk_size:
                    # Chapter too long, split by paragraphs
                    logger.info(f"Chapter '{chapter_name}' is too long ({len(chapter_text)} chars), splitting by paragraphs")
                    chapter_chunks = self._split_paragraphs(
                        chapter_text,
                        chapter_name=chapter_name,
                        start_idx=0
                    )
                    chunks.extend(chapter_chunks)
                else:
                    # Use chapter as single chunk
                    chunk = DocumentChunk(
                        chunk_id=f"{book.id}_chapter_{chapter_idx}",
                        book_id=book.id,
                        book_title=book.title,
                        chapter=chapter_name,
                        chunk_index=len(chunks),
                        text=chapter_text,
                        start_char=0,  # Will be updated later
                        end_char=len(chapter_text),
                    )
                    chunks.append(chunk)
        else:
            # No chapter info, split by paragraphs
            logger.info("No chapter count, using paragraph-based splitting")
            chunks = self._split_paragraphs(content)
            # Update book title
            for chunk in chunks:
                chunk.book_title = book.title
                chunk.book_id = book.id

        # Update chunk indices and positions
        current_pos = 0
        for idx, chunk in enumerate(chunks):
            chunk.chunk_index = idx
            chunk.start_char = current_pos
            chunk.end_char = current_pos + len(chunk.text)
            current_pos = chunk.end_char

        logger.info(f"Created {len(chunks)} chunks")
        return chunks

    def _split_by_chapters(self, content: str) -> List[Tuple[str, str]]:
        """
        Split content by chapter markers.

        Args:
            content: Full text content

        Returns:
            List of (chapter_name, chapter_text) tuples
        """
        chapters = []
        lines = content.split('\n')

        current_chapter = None
        current_text = []

        for line in lines:
            # Check if this line is a chapter marker
            is_chapter = False
            chapter_name = None

            for pattern in self.chapter_patterns:
                if pattern.match(line.strip()):
                    is_chapter = True
                    chapter_name = line.strip()
                    break

            if is_chapter:
                # Save previous chapter
                if current_chapter:
                    chapter_text = '\n'.join(current_text).strip()
                    if chapter_text:
                        chapters.append((current_chapter, chapter_text))

                # Start new chapter
                current_chapter = chapter_name
                current_text = []
            else:
                current_text.append(line)

        # Don't forget the last chapter
        if current_chapter:
            chapter_text = '\n'.join(current_text).strip()
            if chapter_text:
                chapters.append((current_chapter, chapter_text))

        # If no chapters found, return entire content as one chapter
        if not chapters:
            logger.warning("No chapter markers found, treating as single chapter")
            return [("全文", content)]

        return chapters

    def _split_paragraphs(
        self,
        text: str,
        chapter_name: str = None,
        start_idx: int = 0
    ) -> List[DocumentChunk]:
        """
        Split text into paragraph-based chunks.

        Args:
            text: Text to split
            chapter_name: Optional chapter name
            start_idx: Starting chunk index

        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        paragraphs = re.split(r'\n\s*\n', text)  # Split by blank lines

        current_chunk = []
        current_length = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            para_length = len(para)

            # If single paragraph is too long, split by sentences
            if para_length > self.config.max_chunk_size:
                # Save current chunk first
                if current_chunk:
                    chunk_text = '\n\n'.join(current_chunk)
                    chunks.append(self._create_chunk(
                        chunk_text,
                        chapter_name,
                        len(chunks) + start_idx
                    ))
                    current_chunk = []
                    current_length = 0

                # Split long paragraph by sentences
                sentences = self._split_sentences(para)
                for sentence in sentences:
                    if current_length + len(sentence) > self.config.chunk_size:
                        if current_chunk:
                            chunk_text = '\n'.join(current_chunk)
                            chunks.append(self._create_chunk(
                                chunk_text,
                                chapter_name,
                                len(chunks) + start_idx
                            ))
                            current_chunk = []
                            current_length = 0

                    current_chunk.append(sentence)
                    current_length += len(sentence)

            # Check if adding this paragraph exceeds chunk size
            elif current_length + para_length > self.config.chunk_size:
                # Save current chunk
                if current_chunk:
                    chunk_text = '\n\n'.join(current_chunk)
                    chunks.append(self._create_chunk(
                        chunk_text,
                        chapter_name,
                        len(chunks) + start_idx
                    ))

                # Start new chunk
                current_chunk = [para]
                current_length = para_length
            else:
                # Add to current chunk
                current_chunk.append(para)
                current_length += para_length

        # Don't forget the last chunk
        if current_chunk:
            chunk_text = '\n\n'.join(current_chunk)
            chunks.append(self._create_chunk(
                chunk_text,
                chapter_name,
                len(chunks) + start_idx
            ))

        return chunks

    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences (Chinese-aware).

        Args:
            text: Text to split

        Returns:
            List of sentences
        """
        # Split by Chinese punctuation
        sentences = self.sentence_endings.split(text)

        # Merge short sentences
        merged = []
        current = []

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            current.append(sentence)

            # Check if we should merge
            total_length = sum(len(s) for s in current)
            if total_length > 300 or sentence.endswith(('[。！？]')):
                merged.append(''.join(current))
                current = []

        if current:
            merged.append(''.join(current))

        return merged

    def _create_chunk(
        self,
        text: str,
        chapter: str = None,
        index: int = 0
    ) -> DocumentChunk:
        """Create a DocumentChunk object."""
        return DocumentChunk(
            chunk_id=f"temp_{index}",
            book_id="",  # Will be filled later
            book_title="",  # Will be filled later
            chapter=chapter,
            chunk_index=index,
            text=text,
            start_char=0,  # Will be filled later
            end_char=len(text),
        )
