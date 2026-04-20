"""
Document chunking system for Smart Farming Assistant RAG pipeline.

This module implements intelligent document chunking with overlap strategy,
sentence boundary respect, and token-aware splitting for optimal embedding generation.
"""

import re
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from transformers import AutoTokenizer
import nltk
from nltk.tokenize import sent_tokenize

from ..models.data_models import Document, DocumentChunk

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

logger = logging.getLogger(__name__)


@dataclass
class ChunkingConfig:
    """Configuration for document chunking"""
    chunk_size: int = 512  # Maximum tokens per chunk
    overlap: int = 50      # Overlap tokens between chunks
    min_chunk_size: int = 100  # Minimum viable chunk size
    respect_sentences: bool = True  # Respect sentence boundaries
    tokenizer_model: str = "sentence-transformers/all-MiniLM-L6-v2"


class DocumentChunker:
    """
    Document chunker with overlap strategy and sentence boundary respect.
    
    Features:
    - Token-aware chunking with configurable limits
    - Sentence boundary preservation
    - Overlap management between adjacent chunks
    - Metadata extraction and preservation
    - Support for multiple document types
    """
    
    def __init__(self, config: Optional[ChunkingConfig] = None):
        """Initialize document chunker with configuration."""
        self.config = config or ChunkingConfig()
        
        # Initialize tokenizer for token counting
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.config.tokenizer_model,
                use_fast=True
            )
        except Exception as e:
            logger.warning(f"Failed to load tokenizer {self.config.tokenizer_model}: {e}")
            logger.warning("Falling back to simple word-based tokenization")
            self.tokenizer = None
    
    def chunk_document(self, document: Document) -> List[DocumentChunk]:
        """
        Chunk document with overlap, respecting sentence boundaries.
        
        Args:
            document: Document to chunk
            
        Returns:
            List of DocumentChunk objects with proper overlap and metadata
        """
        if not document.content.strip():
            logger.warning(f"Document {document.id} has empty content")
            return []
        
        try:
            # Split document into sentences
            sentences = self._split_into_sentences(document.content)
            
            if not sentences:
                logger.warning(f"No sentences found in document {document.id}")
                return []
            
            # Create chunks with overlap
            chunks = self._create_chunks_with_overlap(document, sentences)
            
            logger.info(f"Created {len(chunks)} chunks for document {document.id}")
            return chunks
            
        except Exception as e:
            logger.error(f"Error chunking document {document.id}: {e}")
            return []
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences using NLTK."""
        try:
            # Clean text
            text = self._clean_text(text)
            
            # Use NLTK sentence tokenizer
            sentences = sent_tokenize(text)
            
            # Filter out very short sentences (likely artifacts)
            sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
            
            return sentences
            
        except Exception as e:
            logger.warning(f"NLTK sentence tokenization failed: {e}")
            # Fallback to simple sentence splitting
            return self._simple_sentence_split(text)
    
    def _simple_sentence_split(self, text: str) -> List[str]:
        """Fallback sentence splitting using regex."""
        # Split on sentence endings followed by whitespace and capital letter
        sentences = re.split(r'[.!?]+\s+(?=[A-Z])', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]
    
    def _clean_text(self, text: str) -> str:
        """Clean text for better sentence tokenization."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Fix common PDF extraction issues
        text = re.sub(r'([a-z])([A-Z])', r'\1. \2', text)  # Missing periods
        text = re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', text)  # Hyphenated words across lines
        
        return text.strip()
    
    def _create_chunks_with_overlap(self, document: Document, sentences: List[str]) -> List[DocumentChunk]:
        """Create chunks with proper overlap management."""
        chunks = []
        current_chunk_sentences = []
        current_tokens = 0
        
        for i, sentence in enumerate(sentences):
            sentence_tokens = self._count_tokens(sentence)
            
            # Check if adding this sentence would exceed chunk size
            if (current_tokens + sentence_tokens > self.config.chunk_size and 
                current_chunk_sentences and 
                current_tokens >= self.config.min_chunk_size):
                
                # Create chunk from current sentences
                chunk = self._create_chunk(
                    document, 
                    current_chunk_sentences, 
                    len(chunks),
                    current_tokens
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                overlap_sentences = self._get_overlap_sentences(
                    current_chunk_sentences, 
                    current_tokens
                )
                current_chunk_sentences = overlap_sentences + [sentence]
                current_tokens = sum(self._count_tokens(s) for s in current_chunk_sentences)
                
            else:
                # Add sentence to current chunk
                current_chunk_sentences.append(sentence)
                current_tokens += sentence_tokens
        
        # Create final chunk if there are remaining sentences
        if current_chunk_sentences:
            chunk = self._create_chunk(
                document, 
                current_chunk_sentences, 
                len(chunks),
                current_tokens
            )
            chunks.append(chunk)
        
        return chunks
    
    def _get_overlap_sentences(self, sentences: List[str], total_tokens: int) -> List[str]:
        """Get sentences for overlap with next chunk."""
        if not sentences or self.config.overlap <= 0:
            return []
        
        overlap_sentences = []
        overlap_tokens = 0
        
        # Start from the end and work backwards
        for sentence in reversed(sentences):
            sentence_tokens = self._count_tokens(sentence)
            
            if overlap_tokens + sentence_tokens <= self.config.overlap:
                overlap_sentences.insert(0, sentence)
                overlap_tokens += sentence_tokens
            else:
                break
        
        return overlap_sentences
    
    def _create_chunk(
        self, 
        document: Document, 
        sentences: List[str], 
        chunk_index: int,
        token_count: int
    ) -> DocumentChunk:
        """Create a DocumentChunk from sentences."""
        content = ' '.join(sentences)
        
        # Extract metadata
        metadata = self._extract_chunk_metadata(document, sentences, chunk_index, token_count)
        
        # Calculate overlap tokens (0 for first chunk)
        overlap_tokens = self.config.overlap if chunk_index > 0 else 0
        
        return DocumentChunk(
            id=f"{document.id}_chunk_{chunk_index}",
            content=content,
            metadata=metadata,
            source_document=document.id,
            chunk_index=chunk_index,
            overlap_tokens=overlap_tokens
        )
    
    def _extract_chunk_metadata(
        self, 
        document: Document, 
        sentences: List[str], 
        chunk_index: int,
        token_count: int
    ) -> Dict[str, Any]:
        """Extract metadata for chunk."""
        metadata = {
            # Document metadata
            "document_title": document.title,
            "document_type": document.source_type,
            "document_categories": document.categories,
            "authority_score": document.authority_score,
            "last_updated": document.last_updated.isoformat(),
            
            # Chunk metadata
            "chunk_index": chunk_index,
            "sentence_count": len(sentences),
            "token_count": token_count,
            "character_count": len(' '.join(sentences)),
            
            # Content analysis
            "starts_with": sentences[0][:50] + "..." if sentences else "",
            "ends_with": "..." + sentences[-1][-50:] if sentences else "",
            
            # Categorization hints
            "contains_numbers": any(char.isdigit() for char in ' '.join(sentences)),
            "contains_measurements": bool(re.search(r'\d+\s*(kg|lb|acre|hectare|gallon|liter)', ' '.join(sentences), re.IGNORECASE)),
            "contains_dates": bool(re.search(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', ' '.join(sentences))),
        }
        
        # Add document-specific metadata if available
        if hasattr(document, 'file_path') and document.file_path:
            metadata["source_file"] = document.file_path
        
        return metadata
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text using the configured tokenizer."""
        if self.tokenizer:
            try:
                return len(self.tokenizer.encode(text, add_special_tokens=False))
            except Exception as e:
                logger.warning(f"Tokenizer failed, using word count: {e}")
        
        # Fallback to word count approximation
        return len(text.split())
    
    def get_chunk_statistics(self, chunks: List[DocumentChunk]) -> Dict[str, Any]:
        """Get statistics about the chunking results."""
        if not chunks:
            return {"total_chunks": 0}
        
        token_counts = [chunk.metadata.get("token_count", 0) for chunk in chunks]
        
        return {
            "total_chunks": len(chunks),
            "avg_tokens_per_chunk": sum(token_counts) / len(token_counts),
            "min_tokens": min(token_counts),
            "max_tokens": max(token_counts),
            "total_tokens": sum(token_counts),
            "overlap_tokens": sum(chunk.overlap_tokens for chunk in chunks),
            "categories": list(set(
                cat for chunk in chunks 
                for cat in chunk.metadata.get("document_categories", [])
            ))
        }
    
    def validate_chunks(self, chunks: List[DocumentChunk]) -> Dict[str, Any]:
        """Validate chunk quality and consistency."""
        issues = []
        
        for i, chunk in enumerate(chunks):
            # Check token limits
            token_count = chunk.metadata.get("token_count", 0)
            if token_count > self.config.chunk_size:
                issues.append(f"Chunk {i} exceeds token limit: {token_count}")
            
            if token_count < self.config.min_chunk_size and i < len(chunks) - 1:
                issues.append(f"Chunk {i} below minimum size: {token_count}")
            
            # Check overlap consistency
            if i > 0 and chunk.overlap_tokens != self.config.overlap:
                issues.append(f"Chunk {i} has incorrect overlap: {chunk.overlap_tokens}")
            
            # Check content quality
            if not chunk.content.strip():
                issues.append(f"Chunk {i} has empty content")
        
        return {
            "is_valid": len(issues) == 0,
            "issues": issues,
            "total_chunks": len(chunks)
        }