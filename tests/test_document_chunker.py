"""
Unit tests for DocumentChunker class.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch
from src.rag.document_chunker import DocumentChunker, ChunkingConfig
from src.models.data_models import Document


class TestDocumentChunker:
    """Test cases for DocumentChunker functionality."""
    
    @pytest.fixture
    def chunker(self):
        """Create a DocumentChunker instance for testing."""
        config = ChunkingConfig(
            chunk_size=100,  # Smaller for testing
            overlap=20,
            min_chunk_size=30
        )
        return DocumentChunker(config)
    
    @pytest.fixture
    def sample_document(self):
        """Create a sample document for testing."""
        content = """
        Tomato blight is a serious disease affecting tomato plants worldwide. 
        The disease is caused by the fungus Phytophthora infestans. 
        Early symptoms include dark spots on leaves and stems. 
        The spots gradually enlarge and develop a white moldy growth. 
        Infected plants may die within days if conditions are favorable. 
        Prevention includes proper spacing and air circulation. 
        Fungicide applications can help control the disease. 
        Resistant varieties are available for some regions. 
        Crop rotation helps reduce disease pressure. 
        Remove infected plant debris after harvest.
        """
        
        return Document(
            id="test_doc_1",
            title="Tomato Blight Management",
            content=content.strip(),
            source_type="pdf",
            authority_score=0.9,
            last_updated=datetime.now(),
            categories=["crop_diseases", "tomato"]
        )
    
    def test_chunk_document_basic(self, chunker, sample_document):
        """Test basic document chunking functionality."""
        chunks = chunker.chunk_document(sample_document)
        
        assert len(chunks) > 0
        assert all(chunk.source_document == sample_document.id for chunk in chunks)
        assert all(chunk.chunk_index == i for i, chunk in enumerate(chunks))
    
    def test_chunk_overlap(self, chunker, sample_document):
        """Test that chunks have proper overlap."""
        chunks = chunker.chunk_document(sample_document)
        
        if len(chunks) > 1:
            # First chunk should have no overlap
            assert chunks[0].overlap_tokens == 0
            
            # Subsequent chunks should have overlap
            for chunk in chunks[1:]:
                assert chunk.overlap_tokens == chunker.config.overlap
    
    def test_token_limits(self, chunker, sample_document):
        """Test that chunks respect token limits."""
        chunks = chunker.chunk_document(sample_document)
        
        for chunk in chunks:
            token_count = chunk.metadata.get("token_count", 0)
            assert token_count <= chunker.config.chunk_size
    
    def test_sentence_boundaries(self, chunker, sample_document):
        """Test that chunks respect sentence boundaries."""
        chunks = chunker.chunk_document(sample_document)
        
        for chunk in chunks:
            # Chunks should end with sentence-ending punctuation or be the last chunk
            content = chunk.content.strip()
            if chunk.chunk_index < len(chunks) - 1:
                # Not the last chunk, should end properly
                assert content.endswith(('.', '!', '?')) or content.endswith('.')
    
    def test_metadata_extraction(self, chunker, sample_document):
        """Test that chunk metadata is properly extracted."""
        chunks = chunker.chunk_document(sample_document)
        
        for chunk in chunks:
            metadata = chunk.metadata
            
            # Check required metadata fields
            assert "document_title" in metadata
            assert "document_type" in metadata
            assert "document_categories" in metadata
            assert "chunk_index" in metadata
            assert "sentence_count" in metadata
            assert "token_count" in metadata
            assert "character_count" in metadata
            
            # Check values
            assert metadata["document_title"] == sample_document.title
            assert metadata["document_type"] == sample_document.source_type
            assert metadata["document_categories"] == sample_document.categories
            assert metadata["chunk_index"] == chunk.chunk_index
    
    def test_empty_document(self, chunker):
        """Test handling of empty documents."""
        empty_doc = Document(
            id="empty_doc",
            title="Empty Document",
            content="",
            source_type="text",
            authority_score=0.5,
            last_updated=datetime.now(),
            categories=["test"]
        )
        
        chunks = chunker.chunk_document(empty_doc)
        assert len(chunks) == 0
    
    def test_very_short_document(self, chunker):
        """Test handling of very short documents."""
        short_doc = Document(
            id="short_doc",
            title="Short Document",
            content="This is a very short document with minimal content.",
            source_type="text",
            authority_score=0.5,
            last_updated=datetime.now(),
            categories=["test"]
        )
        
        chunks = chunker.chunk_document(short_doc)
        assert len(chunks) == 1
        assert chunks[0].content == short_doc.content
        assert chunks[0].overlap_tokens == 0
    
    def test_long_document_multiple_chunks(self, chunker):
        """Test chunking of long documents that require multiple chunks."""
        # Create a long document
        long_content = " ".join([
            f"This is sentence number {i} in a very long agricultural document about farming practices."
            for i in range(50)
        ])
        
        long_doc = Document(
            id="long_doc",
            title="Long Agricultural Document",
            content=long_content,
            source_type="pdf",
            authority_score=0.8,
            last_updated=datetime.now(),
            categories=["farming", "practices"]
        )
        
        chunks = chunker.chunk_document(long_doc)
        
        # Should create multiple chunks
        assert len(chunks) > 1
        
        # Check overlap between adjacent chunks
        for i in range(1, len(chunks)):
            assert chunks[i].overlap_tokens == chunker.config.overlap
    
    def test_chunk_statistics(self, chunker, sample_document):
        """Test chunk statistics calculation."""
        chunks = chunker.chunk_document(sample_document)
        stats = chunker.get_chunk_statistics(chunks)
        
        assert "total_chunks" in stats
        assert "avg_tokens_per_chunk" in stats
        assert "min_tokens" in stats
        assert "max_tokens" in stats
        assert "total_tokens" in stats
        assert "overlap_tokens" in stats
        assert "categories" in stats
        
        assert stats["total_chunks"] == len(chunks)
        assert stats["categories"] == sample_document.categories
    
    def test_chunk_validation(self, chunker, sample_document):
        """Test chunk validation functionality."""
        chunks = chunker.chunk_document(sample_document)
        validation = chunker.validate_chunks(chunks)
        
        assert "is_valid" in validation
        assert "issues" in validation
        assert "total_chunks" in validation
        
        assert validation["total_chunks"] == len(chunks)
        # For a properly chunked document, should be valid
        assert validation["is_valid"] is True
        assert len(validation["issues"]) == 0
    
    def test_tokenizer_fallback(self):
        """Test fallback when tokenizer fails to load."""
        with patch('src.rag.document_chunker.AutoTokenizer.from_pretrained') as mock_tokenizer:
            mock_tokenizer.side_effect = Exception("Tokenizer failed")
            
            chunker = DocumentChunker()
            assert chunker.tokenizer is None
            
            # Should still work with word-based counting
            text = "This is a test sentence."
            token_count = chunker._count_tokens(text)
            assert token_count == len(text.split())
    
    def test_sentence_splitting_fallback(self, chunker):
        """Test fallback sentence splitting when NLTK fails."""
        with patch('src.rag.document_chunker.sent_tokenize') as mock_sent_tokenize:
            mock_sent_tokenize.side_effect = Exception("NLTK failed")
            
            text = "First sentence. Second sentence! Third sentence?"
            sentences = chunker._split_into_sentences(text)
            
            # Should fall back to regex splitting
            assert len(sentences) >= 2  # Should split on sentence boundaries
    
    def test_text_cleaning(self, chunker):
        """Test text cleaning functionality."""
        dirty_text = "This   has    excessive   whitespace.And missing periods between sentences."
        clean_text = chunker._clean_text(dirty_text)
        
        # Should normalize whitespace
        assert "   " not in clean_text
        # Should handle missing periods
        assert ". And" in clean_text or ".And" in clean_text
    
    def test_custom_config(self):
        """Test DocumentChunker with custom configuration."""
        custom_config = ChunkingConfig(
            chunk_size=200,
            overlap=30,
            min_chunk_size=50,
            respect_sentences=True
        )
        
        chunker = DocumentChunker(custom_config)
        
        assert chunker.config.chunk_size == 200
        assert chunker.config.overlap == 30
        assert chunker.config.min_chunk_size == 50
        assert chunker.config.respect_sentences is True
    
    def test_chunk_content_analysis(self, chunker, sample_document):
        """Test content analysis in chunk metadata."""
        chunks = chunker.chunk_document(sample_document)
        
        for chunk in chunks:
            metadata = chunk.metadata
            
            # Check content analysis fields
            assert "contains_numbers" in metadata
            assert "contains_measurements" in metadata
            assert "contains_dates" in metadata
            assert "starts_with" in metadata
            assert "ends_with" in metadata
            
            # Check that starts_with and ends_with are not empty
            assert len(metadata["starts_with"]) > 0
            assert len(metadata["ends_with"]) > 0


class TestChunkingConfig:
    """Test cases for ChunkingConfig."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = ChunkingConfig()
        
        assert config.chunk_size == 512
        assert config.overlap == 50
        assert config.min_chunk_size == 100
        assert config.respect_sentences is True
        assert config.tokenizer_model == "sentence-transformers/all-MiniLM-L6-v2"
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = ChunkingConfig(
            chunk_size=1024,
            overlap=100,
            min_chunk_size=200,
            respect_sentences=False,
            tokenizer_model="custom-model"
        )
        
        assert config.chunk_size == 1024
        assert config.overlap == 100
        assert config.min_chunk_size == 200
        assert config.respect_sentences is False
        assert config.tokenizer_model == "custom-model"


@pytest.mark.asyncio
class TestDocumentChunkerIntegration:
    """Integration tests for DocumentChunker with real-world scenarios."""
    
    @pytest.fixture
    def agricultural_document(self):
        """Create a realistic agricultural document for testing."""
        content = """
        Integrated Pest Management for Corn Production
        
        Integrated Pest Management (IPM) is a comprehensive approach to managing pests in corn production. 
        This strategy combines biological, cultural, physical, and chemical tools to minimize economic, 
        health, and environmental risks.
        
        Key Components of IPM:
        
        1. Monitoring and Identification
        Regular field scouting is essential for early pest detection. Farmers should inspect fields 
        weekly during the growing season. Look for signs of insect damage, disease symptoms, and 
        weed pressure. Proper identification of pests and beneficial insects is crucial for making 
        informed management decisions.
        
        2. Economic Thresholds
        Treatment decisions should be based on economic thresholds rather than pest presence alone. 
        For corn rootworm, the threshold is typically 0.75 beetles per plant during pollination. 
        European corn borer thresholds vary by growth stage: 50% of plants with egg masses or 
        young larvae before tasseling.
        
        3. Cultural Controls
        Crop rotation is one of the most effective cultural practices for pest management. 
        Rotating corn with soybeans disrupts pest life cycles and reduces population buildup. 
        Planting date adjustments can help avoid peak pest pressure periods. Early planting 
        may reduce corn rootworm damage, while delayed planting can avoid first-generation 
        European corn borer.
        
        4. Biological Controls
        Beneficial insects play a crucial role in natural pest suppression. Lady beetles, 
        lacewings, and parasitic wasps help control aphids and other soft-bodied insects. 
        Preserve beneficial populations by avoiding broad-spectrum insecticides when possible. 
        Consider releasing beneficial insects in areas with low natural populations.
        
        5. Chemical Controls
        When chemical intervention is necessary, select products that are effective against 
        target pests while minimizing impact on beneficial species. Rotate insecticide modes 
        of action to prevent resistance development. Follow label instructions carefully for 
        application rates, timing, and safety precautions.
        
        Implementation Strategy:
        
        Successful IPM implementation requires careful planning and record keeping. Develop 
        field-specific management plans based on historical pest problems and current conditions. 
        Keep detailed records of pest populations, treatment decisions, and outcomes. This 
        information helps refine management strategies over time.
        
        Economic Benefits:
        
        IPM programs typically reduce pesticide costs by 20-50% while maintaining or improving 
        yields. The approach also reduces environmental impact and preserves beneficial insect 
        populations. Long-term sustainability is enhanced through reduced pesticide resistance 
        and improved soil health.
        """
        
        return Document(
            id="ipm_corn_doc",
            title="Integrated Pest Management for Corn Production",
            content=content.strip(),
            source_type="pdf",
            authority_score=0.95,
            last_updated=datetime.now(),
            categories=["pest_management", "corn", "ipm", "sustainable_agriculture"]
        )
    
    def test_realistic_document_chunking(self, agricultural_document):
        """Test chunking of a realistic agricultural document."""
        chunker = DocumentChunker()
        chunks = chunker.chunk_document(agricultural_document)
        
        # Should create multiple chunks for this long document
        assert len(chunks) > 1
        
        # Verify chunk properties
        for i, chunk in enumerate(chunks):
            # Check basic properties
            assert chunk.source_document == agricultural_document.id
            assert chunk.chunk_index == i
            
            # Check token limits
            token_count = chunk.metadata.get("token_count", 0)
            assert token_count <= 512  # Default chunk size
            
            # Check overlap (except first chunk)
            if i > 0:
                assert chunk.overlap_tokens == 50  # Default overlap
            else:
                assert chunk.overlap_tokens == 0
        
        # Verify statistics
        stats = chunker.get_chunk_statistics(chunks)
        assert stats["total_chunks"] == len(chunks)
        assert "pest_management" in stats["categories"]
        assert "corn" in stats["categories"]
        
        # Verify validation
        validation = chunker.validate_chunks(chunks)
        assert validation["is_valid"] is True
        assert len(validation["issues"]) == 0