"""
Integration tests for DocumentChunker with real agricultural documents.
"""

import pytest
from datetime import datetime
from src.rag.document_chunker import DocumentChunker, ChunkingConfig
from src.models.data_models import Document


class TestDocumentChunkerIntegration:
    """Integration tests with realistic agricultural content."""
    
    @pytest.fixture
    def production_chunker(self):
        """Create a DocumentChunker with production-like configuration."""
        config = ChunkingConfig(
            chunk_size=512,
            overlap=50,
            min_chunk_size=100,
            respect_sentences=True
        )
        return DocumentChunker(config)
    
    @pytest.fixture
    def corn_disease_document(self):
        """Real-world corn disease management document."""
        content = """
        Corn Leaf Blight Management Guide
        
        Northern corn leaf blight (NCLB) and southern corn leaf blight (SCLB) are two of the most 
        economically important foliar diseases of corn in the United States. These diseases can 
        cause significant yield losses if not properly managed through integrated approaches.
        
        Disease Identification and Symptoms
        
        Northern corn leaf blight is caused by the fungus Exserohilum turcicum. The disease first 
        appears as small, oval, gray-green lesions on lower leaves. As the disease progresses, 
        lesions become elongated, cigar-shaped, and tan to brown in color with distinct dark borders. 
        Lesions can be 1 to 6 inches long and may eventually cover the entire leaf surface.
        
        Southern corn leaf blight is caused by Bipolaris maydis. Initial symptoms appear as small, 
        tan spots with reddish-brown borders on lower leaves. Lesions are typically smaller and 
        more oval-shaped compared to NCLB, ranging from 1/4 to 1/2 inch in length. In severe 
        infections, lesions may coalesce and cause entire leaves to die.
        
        Environmental Conditions
        
        Both diseases favor warm, humid conditions with extended periods of leaf wetness. Northern 
        corn leaf blight develops optimally at temperatures between 64-81°F with high humidity. 
        Southern corn leaf blight prefers slightly warmer conditions, developing best at 77-86°F. 
        Dense plant populations, reduced tillage systems, and corn-on-corn rotations increase 
        disease pressure for both pathogens.
        
        Management Strategies
        
        Effective management requires an integrated approach combining cultural practices, resistant 
        varieties, and fungicide applications when necessary. Crop rotation with non-host crops 
        such as soybeans reduces inoculum levels and disease pressure. Tillage practices that 
        incorporate crop residue help reduce overwintering inoculum sources.
        
        Resistant varieties provide the most economical and environmentally sound management option. 
        Many commercial hybrids have good to excellent resistance to both diseases. Consult with 
        local seed dealers and extension specialists to select appropriate varieties for your region.
        
        Fungicide Applications
        
        Fungicide applications may be economically justified when susceptible varieties are grown 
        under high disease pressure conditions. Applications are most effective when made preventively 
        or at the first sign of disease development. Strobilurin fungicides (QoI group) and triazole 
        fungicides (DMI group) are commonly used for leaf blight management.
        
        Timing of fungicide applications is critical for effectiveness. Applications made between 
        VT (tasseling) and R2 (blister stage) growth stages typically provide the best return on 
        investment. Multiple applications may be necessary in high-pressure situations or when 
        using susceptible varieties.
        
        Economic Considerations
        
        Treatment decisions should be based on economic thresholds that consider crop value, 
        treatment costs, and expected yield response. Generally, fungicide applications are 
        most profitable when disease pressure is moderate to high, grain prices are favorable, 
        and environmental conditions favor continued disease development.
        
        Monitoring and Scouting
        
        Regular field scouting is essential for early disease detection and timely management 
        decisions. Begin scouting at the V6 growth stage and continue through grain fill. 
        Focus on lower leaves first, as both diseases typically start on lower canopy leaves 
        and progress upward. Document disease incidence and severity to track progression 
        and evaluate management effectiveness.
        """
        
        return Document(
            id="corn_leaf_blight_guide",
            title="Corn Leaf Blight Management Guide",
            content=content.strip(),
            source_type="pdf",
            authority_score=0.95,
            last_updated=datetime.now(),
            categories=["crop_diseases", "corn", "fungal_diseases", "integrated_management"]
        )
    
    def test_realistic_agricultural_document_chunking(self, production_chunker, corn_disease_document):
        """Test chunking of a realistic agricultural document."""
        chunks = production_chunker.chunk_document(corn_disease_document)
        
        # Should create multiple chunks for this long document
        assert len(chunks) > 1, "Long document should create multiple chunks"
        print(f"Created {len(chunks)} chunks from corn disease document")
        
        # Verify each chunk meets requirements
        for i, chunk in enumerate(chunks):
            print(f"\nChunk {i}:")
            print(f"  Token count: {chunk.metadata.get('token_count', 0)}")
            print(f"  Sentence count: {chunk.metadata.get('sentence_count', 0)}")
            print(f"  Overlap tokens: {chunk.overlap_tokens}")
            print(f"  Content preview: {chunk.content[:100]}...")
            
            # Verify basic properties
            assert chunk.source_document == corn_disease_document.id
            assert chunk.chunk_index == i
            
            # Verify token limits
            token_count = chunk.metadata.get("token_count", 0)
            assert token_count <= 512, f"Chunk {i} exceeds token limit: {token_count}"
            assert token_count > 0, f"Chunk {i} should have positive token count"
            
            # Verify overlap (except first chunk)
            if i > 0:
                assert chunk.overlap_tokens == 50, f"Chunk {i} should have 50 overlap tokens"
            else:
                assert chunk.overlap_tokens == 0, "First chunk should have no overlap"
            
            # Verify metadata completeness
            required_metadata = [
                "document_title", "document_type", "document_categories",
                "chunk_index", "sentence_count", "token_count"
            ]
            for field in required_metadata:
                assert field in chunk.metadata, f"Chunk {i} missing metadata field: {field}"
        
        # Verify statistics
        stats = production_chunker.get_chunk_statistics(chunks)
        print(f"\nChunking Statistics:")
        print(f"  Total chunks: {stats['total_chunks']}")
        print(f"  Average tokens per chunk: {stats['avg_tokens_per_chunk']:.1f}")
        print(f"  Token range: {stats['min_tokens']} - {stats['max_tokens']}")
        print(f"  Total tokens: {stats['total_tokens']}")
        print(f"  Overlap tokens: {stats['overlap_tokens']}")
        print(f"  Categories: {stats['categories']}")
        
        assert stats["total_chunks"] == len(chunks)
        assert "crop_diseases" in stats["categories"]
        assert "corn" in stats["categories"]
        
        # Verify validation passes
        validation = production_chunker.validate_chunks(chunks)
        print(f"\nValidation Results:")
        print(f"  Is valid: {validation['is_valid']}")
        print(f"  Issues: {validation['issues']}")
        
        assert validation["is_valid"], f"Chunks should be valid: {validation['issues']}"
    
    def test_chunk_content_quality(self, production_chunker, corn_disease_document):
        """Test that chunks maintain content quality and readability."""
        chunks = production_chunker.chunk_document(corn_disease_document)
        
        for i, chunk in enumerate(chunks):
            content = chunk.content.strip()
            
            # Content should not be empty
            assert len(content) > 0, f"Chunk {i} should not be empty"
            
            # Content should be readable (not cut off mid-word)
            words = content.split()
            assert len(words) > 5, f"Chunk {i} should contain multiple words"
            
            # Should not start or end with partial words (basic check)
            first_word = words[0] if words else ""
            last_word = words[-1] if words else ""
            
            # First word should start with capital letter or be reasonable
            assert len(first_word) > 0, f"Chunk {i} should have valid first word"
            
            # Last word should not be obviously truncated
            assert len(last_word) > 0, f"Chunk {i} should have valid last word"
            
            # Content should contain agricultural terms (domain relevance)
            content_lower = content.lower()
            agricultural_indicators = [
                "corn", "disease", "blight", "fungus", "leaf", "plant", "crop",
                "management", "fungicide", "resistance", "yield", "field"
            ]
            
            found_indicators = [term for term in agricultural_indicators if term in content_lower]
            assert len(found_indicators) > 0, f"Chunk {i} should contain agricultural terms"
    
    def test_chunk_overlap_quality(self, production_chunker, corn_disease_document):
        """Test that overlaps between chunks are meaningful."""
        chunks = production_chunker.chunk_document(corn_disease_document)
        
        if len(chunks) < 2:
            pytest.skip("Need at least 2 chunks to test overlap")
        
        for i in range(1, len(chunks)):
            current_chunk = chunks[i]
            previous_chunk = chunks[i-1]
            
            # Should have overlap
            assert current_chunk.overlap_tokens > 0, f"Chunk {i} should have overlap"
            
            # Overlap should be reasonable (not too large)
            assert current_chunk.overlap_tokens <= 50, f"Chunk {i} overlap should not exceed 50 tokens"
            
            # Check for actual content overlap (basic heuristic)
            current_words = set(current_chunk.content.lower().split()[:20])  # First 20 words
            previous_words = set(previous_chunk.content.lower().split()[-20:])  # Last 20 words
            
            # Should have some word overlap
            common_words = current_words & previous_words
            assert len(common_words) > 0, f"Chunks {i-1} and {i} should have some overlapping content"
    
    def test_metadata_extraction_quality(self, production_chunker, corn_disease_document):
        """Test that extracted metadata is accurate and useful."""
        chunks = production_chunker.chunk_document(corn_disease_document)
        
        for chunk in chunks:
            metadata = chunk.metadata
            
            # Document metadata should be preserved
            assert metadata["document_title"] == corn_disease_document.title
            assert metadata["document_type"] == corn_disease_document.source_type
            assert metadata["document_categories"] == corn_disease_document.categories
            assert metadata["authority_score"] == corn_disease_document.authority_score
            
            # Content analysis should be reasonable
            content = chunk.content
            
            # Token count should be reasonable
            token_count = metadata["token_count"]
            word_count = len(content.split())
            assert token_count >= word_count * 0.7, "Token count should be reasonable relative to word count"
            assert token_count <= word_count * 1.5, "Token count should not be excessively high"
            
            # Character count should match
            assert metadata["character_count"] == len(content)
            
            # Sentence count should be positive
            assert metadata["sentence_count"] > 0, "Should have positive sentence count"
            
            # Content flags should be accurate
            contains_numbers = any(char.isdigit() for char in content)
            assert metadata["contains_numbers"] == contains_numbers, "Number detection should be accurate"
            
            # Preview text should be meaningful
            starts_with = metadata["starts_with"]
            ends_with = metadata["ends_with"]
            
            assert len(starts_with) > 0, "Should have meaningful start preview"
            assert len(ends_with) > 0, "Should have meaningful end preview"
            assert starts_with in content, "Start preview should be from actual content"
            assert ends_with in content, "End preview should be from actual content"