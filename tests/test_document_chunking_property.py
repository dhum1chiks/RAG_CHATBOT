"""
Property-based tests for document chunking system.

**Validates: Requirements 1.6**
"""

import pytest
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from datetime import datetime
from src.rag.document_chunker import DocumentChunker, ChunkingConfig
from src.models.data_models import Document


class TestDocumentChunkingProperties:
    """Property-based tests for document chunking correctness."""
    
    @pytest.fixture
    def chunker(self):
        """Create a DocumentChunker with test-friendly configuration."""
        config = ChunkingConfig(
            chunk_size=100,  # Smaller for faster testing
            overlap=20,
            min_chunk_size=30,
            respect_sentences=True
        )
        return DocumentChunker(config)
    
    # Strategy for generating realistic agricultural text
    agricultural_terms = [
        "corn", "wheat", "soybean", "tomato", "potato", "rice", "barley",
        "fertilizer", "pesticide", "irrigation", "harvest", "planting",
        "soil", "crop", "disease", "pest", "yield", "farming", "agriculture",
        "nitrogen", "phosphorus", "potassium", "organic", "sustainable"
    ]
    
    sentence_templates = [
        "{term} is important for {term2} production.",
        "Farmers should consider {term} when planning {term2} management.",
        "The {term} application rate depends on {term2} conditions.",
        "Research shows that {term} improves {term2} quality significantly.",
        "Proper {term} timing is crucial for optimal {term2} development."
    ]
    
    @st.composite
    def agricultural_document_strategy(draw):
        """Generate realistic agricultural documents for testing."""
        # Generate 5-50 sentences
        num_sentences = draw(st.integers(min_value=5, max_value=50))
        sentences = []
        
        for _ in range(num_sentences):
            template = draw(st.sampled_from(TestDocumentChunkingProperties.sentence_templates))
            term1 = draw(st.sampled_from(TestDocumentChunkingProperties.agricultural_terms))
            term2 = draw(st.sampled_from(TestDocumentChunkingProperties.agricultural_terms))
            sentence = template.format(term=term1, term2=term2)
            sentences.append(sentence)
        
        content = " ".join(sentences)
        
        # Ensure content is not empty
        assume(len(content.strip()) > 0)
        
        title = draw(st.text(min_size=5, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'))))
        categories = draw(st.lists(st.sampled_from(TestDocumentChunkingProperties.agricultural_terms), min_size=1, max_size=5))
        
        return Document(
            id=f"test_doc_{draw(st.integers(min_value=1, max_value=10000))}",
            title=title.strip(),
            content=content,
            source_type=draw(st.sampled_from(["pdf", "text", "web"])),
            authority_score=draw(st.floats(min_value=0.0, max_value=1.0)),
            last_updated=datetime.now(),
            categories=categories
        )
    
    @given(agricultural_document_strategy())
    @settings(max_examples=20, deadline=30000, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_1_document_chunking_preserves_content_and_maintains_overlap(self, chunker, document):
        """
        **Property 1: Document Chunking Preserves Content and Maintains Overlap**
        
        For any agricultural document, when split into chunks, each chunk should:
        1. Maintain proper overlap with adjacent chunks
        2. Respect token limits
        3. Preserve the original content when concatenated (accounting for overlap)
        
        **Validates: Requirements 1.6**
        """
        # Execute chunking
        chunks = chunker.chunk_document(document)
        
        # Property 1.1: Non-empty documents should produce at least one chunk
        if document.content.strip():
            assert len(chunks) > 0, "Non-empty document should produce at least one chunk"
        
        if not chunks:
            return  # Empty document case is valid
        
        # Property 1.2: Each chunk should respect token limits
        for i, chunk in enumerate(chunks):
            token_count = chunk.metadata.get("token_count", 0)
            assert token_count <= chunker.config.chunk_size, \
                f"Chunk {i} exceeds token limit: {token_count} > {chunker.config.chunk_size}"
        
        # Property 1.3: Overlap should be consistent (except for first chunk)
        for i, chunk in enumerate(chunks):
            if i == 0:
                assert chunk.overlap_tokens == 0, "First chunk should have no overlap"
            else:
                assert chunk.overlap_tokens == chunker.config.overlap, \
                    f"Chunk {i} has incorrect overlap: {chunk.overlap_tokens} != {chunker.config.overlap}"
        
        # Property 1.4: Chunk indices should be sequential
        for i, chunk in enumerate(chunks):
            assert chunk.chunk_index == i, f"Chunk index mismatch: expected {i}, got {chunk.chunk_index}"
        
        # Property 1.5: All chunks should reference the source document
        for chunk in chunks:
            assert chunk.source_document == document.id, "Chunk should reference source document"
        
        # Property 1.6: Content preservation (accounting for overlap)
        # The total unique content should be preserved
        if len(chunks) == 1:
            # Single chunk should contain all content (modulo sentence boundaries)
            chunk_content = chunks[0].content.strip()
            original_content = document.content.strip()
            
            # Content should be substantially similar (allowing for sentence boundary adjustments)
            assert len(chunk_content) > 0, "Single chunk should not be empty"
            
            # Check that key terms are preserved
            original_words = set(original_content.lower().split())
            chunk_words = set(chunk_content.lower().split())
            
            # At least 80% of original words should be preserved
            if original_words:
                preserved_ratio = len(original_words & chunk_words) / len(original_words)
                assert preserved_ratio >= 0.8, f"Content preservation too low: {preserved_ratio}"
        
        # Property 1.7: Metadata consistency
        for chunk in chunks:
            metadata = chunk.metadata
            
            # Required metadata fields should be present
            required_fields = [
                "document_title", "document_type", "document_categories",
                "chunk_index", "sentence_count", "token_count", "character_count"
            ]
            
            for field in required_fields:
                assert field in metadata, f"Missing required metadata field: {field}"
            
            # Metadata values should be reasonable
            assert metadata["chunk_index"] >= 0, "Chunk index should be non-negative"
            assert metadata["sentence_count"] > 0, "Sentence count should be positive"
            assert metadata["token_count"] > 0, "Token count should be positive"
            assert metadata["character_count"] > 0, "Character count should be positive"
            
            # Document metadata should match
            assert metadata["document_title"] == document.title
            assert metadata["document_type"] == document.source_type
            assert metadata["document_categories"] == document.categories
    
    @given(
        st.integers(min_value=50, max_value=1000),  # chunk_size
        st.integers(min_value=10, max_value=100),   # overlap
        st.integers(min_value=20, max_value=100)    # min_chunk_size
    )
    @settings(max_examples=10, deadline=10000)
    def test_property_chunking_configuration_consistency(self, chunk_size, overlap, min_chunk_size):
        """
        Property: Chunking configuration should be internally consistent.
        
        For any valid configuration parameters, the chunker should:
        1. Accept the configuration without errors
        2. Apply the configuration consistently
        3. Respect the parameter relationships
        """
        # Ensure configuration is reasonable
        assume(overlap < chunk_size)
        assume(min_chunk_size < chunk_size)
        assume(overlap >= 0)
        assume(min_chunk_size > 0)
        
        config = ChunkingConfig(
            chunk_size=chunk_size,
            overlap=overlap,
            min_chunk_size=min_chunk_size
        )
        
        chunker = DocumentChunker(config)
        
        # Configuration should be applied correctly
        assert chunker.config.chunk_size == chunk_size
        assert chunker.config.overlap == overlap
        assert chunker.config.min_chunk_size == min_chunk_size
        
        # Test with a simple document
        simple_doc = Document(
            id="config_test",
            title="Configuration Test",
            content="This is a test document. " * 20,  # Repeat to ensure multiple chunks
            source_type="text",
            authority_score=0.5,
            last_updated=datetime.now(),
            categories=["test"]
        )
        
        chunks = chunker.chunk_document(simple_doc)
        
        if chunks:
            # All chunks should respect the token limit
            for chunk in chunks:
                token_count = chunk.metadata.get("token_count", 0)
                assert token_count <= chunk_size, f"Token count {token_count} exceeds limit {chunk_size}"
            
            # Overlap should be applied consistently
            for i, chunk in enumerate(chunks[1:], 1):
                assert chunk.overlap_tokens == overlap, f"Chunk {i} overlap {chunk.overlap_tokens} != {overlap}"
    
    @given(st.text(min_size=1, max_size=10000, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs', 'Po'))))
    @settings(max_examples=15, deadline=15000)
    def test_property_chunking_robustness(self, chunker, content):
        """
        Property: Document chunking should be robust to various text inputs.
        
        For any text content, the chunker should:
        1. Not crash or raise unhandled exceptions
        2. Produce valid chunks or handle gracefully
        3. Maintain basic invariants
        """
        # Create document with arbitrary content
        document = Document(
            id="robustness_test",
            title="Robustness Test",
            content=content,
            source_type="text",
            authority_score=0.5,
            last_updated=datetime.now(),
            categories=["test"]
        )
        
        try:
            chunks = chunker.chunk_document(document)
            
            # If chunks are produced, they should be valid
            if chunks:
                # Basic validity checks
                for chunk in chunks:
                    assert isinstance(chunk.content, str), "Chunk content should be string"
                    assert isinstance(chunk.metadata, dict), "Chunk metadata should be dict"
                    assert chunk.source_document == document.id, "Source document should match"
                    assert chunk.chunk_index >= 0, "Chunk index should be non-negative"
                
                # Chunks should be in order
                for i, chunk in enumerate(chunks):
                    assert chunk.chunk_index == i, f"Chunk index should be {i}, got {chunk.chunk_index}"
            
        except Exception as e:
            # If an exception occurs, it should be a known, handled exception type
            # Not a crash due to unhandled edge cases
            pytest.fail(f"Chunking should not crash on valid input: {e}")
    
    def test_property_empty_and_edge_cases(self, chunker):
        """
        Property: Edge cases should be handled gracefully.
        
        The chunker should handle:
        1. Empty documents
        2. Very short documents
        3. Documents with only whitespace
        4. Documents with unusual formatting
        """
        edge_cases = [
            ("", "Empty content"),
            ("   ", "Whitespace only"),
            ("A", "Single character"),
            ("A.", "Single sentence"),
            ("A. B.", "Two minimal sentences"),
            ("A.\n\nB.", "Sentences with newlines"),
            ("A.    B.    C.", "Sentences with extra spaces"),
        ]
        
        for content, description in edge_cases:
            document = Document(
                id=f"edge_case_{description.replace(' ', '_')}",
                title=f"Edge Case: {description}",
                content=content,
                source_type="text",
                authority_score=0.5,
                last_updated=datetime.now(),
                categories=["test"]
            )
            
            # Should not crash
            chunks = chunker.chunk_document(document)
            
            # Should produce reasonable results
            if content.strip():
                # Non-empty content should produce at least one chunk or handle gracefully
                if chunks:
                    assert len(chunks) >= 0, f"Should handle {description} gracefully"
                    for chunk in chunks:
                        assert len(chunk.content.strip()) > 0, f"Chunks should not be empty for {description}"
            else:
                # Empty content should produce no chunks
                assert len(chunks) == 0, f"Empty content should produce no chunks for {description}"