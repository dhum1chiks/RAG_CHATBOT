#!/usr/bin/env python3
"""
Document Chunking System Demo

This script demonstrates the DocumentChunker functionality with a sample agricultural document.
"""

import sys
import os
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.rag.document_chunker import DocumentChunker, ChunkingConfig
from src.models.data_models import Document


def main():
    """Demonstrate document chunking with agricultural content."""
    
    print("=== Smart Farming Assistant - Document Chunking Demo ===\n")
    
    # Create a sample agricultural document
    sample_content = """
    Sustainable Soil Management Practices for Modern Agriculture
    
    Soil health is the foundation of productive and sustainable agricultural systems. 
    Healthy soils support plant growth, regulate water flow, filter pollutants, and 
    store carbon. Implementing sustainable soil management practices is essential 
    for maintaining long-term agricultural productivity while protecting environmental resources.
    
    Key Principles of Soil Health
    
    Soil health is determined by biological, chemical, and physical properties that 
    work together to support plant growth and ecosystem functions. Biological activity 
    includes the presence of beneficial microorganisms, earthworms, and other soil fauna 
    that decompose organic matter and cycle nutrients. Chemical properties involve soil 
    pH, nutrient availability, and cation exchange capacity. Physical properties include 
    soil structure, porosity, and water-holding capacity.
    
    Cover Crop Benefits
    
    Cover crops are plants grown specifically to benefit the soil and overall farming 
    system rather than for harvest. They provide numerous benefits including erosion 
    control, nitrogen fixation, organic matter addition, and weed suppression. Legume 
    cover crops such as crimson clover and hairy vetch can fix atmospheric nitrogen, 
    reducing the need for synthetic fertilizers. Grass cover crops like winter rye 
    and annual ryegrass excel at scavenging residual nutrients and preventing soil erosion.
    
    Crop Rotation Strategies
    
    Crop rotation involves growing different crops in sequence on the same field over 
    multiple growing seasons. This practice breaks pest and disease cycles, improves 
    soil fertility, and enhances biodiversity. A typical corn-soybean rotation in the 
    Midwest provides nitrogen fixation from soybeans and utilizes different rooting 
    depths and nutrient requirements. Including small grains and forages in rotation 
    systems can further diversify the cropping system and provide additional soil benefits.
    
    Reduced Tillage Systems
    
    Minimizing soil disturbance through reduced tillage practices helps maintain soil 
    structure, reduce erosion, and preserve soil organic matter. No-till systems leave 
    crop residues on the soil surface, providing protection from wind and water erosion 
    while supporting beneficial soil organisms. Strip-till systems disturb only narrow 
    bands where crops are planted, combining some benefits of conventional tillage with 
    soil conservation advantages.
    
    Nutrient Management
    
    Efficient nutrient management involves applying the right fertilizer source at the 
    right rate, time, and place to maximize crop uptake while minimizing environmental 
    losses. Soil testing provides essential information about nutrient availability and 
    pH levels. Precision agriculture technologies enable variable-rate applications 
    based on field-specific conditions. Organic amendments such as compost and manure 
    provide slow-release nutrients while improving soil organic matter content.
    """
    
    # Create document object
    document = Document(
        id="soil_management_guide",
        title="Sustainable Soil Management Practices for Modern Agriculture",
        content=sample_content.strip(),
        source_type="pdf",
        authority_score=0.92,
        last_updated=datetime.now(),
        categories=["soil_health", "sustainable_agriculture", "crop_management"]
    )
    
    print(f"Original Document:")
    print(f"  Title: {document.title}")
    print(f"  Content length: {len(document.content)} characters")
    print(f"  Categories: {', '.join(document.categories)}")
    print(f"  Authority score: {document.authority_score}")
    print()
    
    # Create chunker with production configuration
    config = ChunkingConfig(
        chunk_size=512,
        overlap=50,
        min_chunk_size=100,
        respect_sentences=True
    )
    
    chunker = DocumentChunker(config)
    
    print(f"Chunking Configuration:")
    print(f"  Chunk size: {config.chunk_size} tokens")
    print(f"  Overlap: {config.overlap} tokens")
    print(f"  Minimum chunk size: {config.min_chunk_size} tokens")
    print(f"  Respect sentences: {config.respect_sentences}")
    print(f"  Tokenizer model: {config.tokenizer_model}")
    print()
    
    # Perform chunking
    print("Performing document chunking...")
    chunks = chunker.chunk_document(document)
    print(f"Created {len(chunks)} chunks\n")
    
    # Display chunk details
    for i, chunk in enumerate(chunks):
        print(f"--- Chunk {i + 1} ---")
        print(f"ID: {chunk.id}")
        print(f"Source Document: {chunk.source_document}")
        print(f"Chunk Index: {chunk.chunk_index}")
        print(f"Overlap Tokens: {chunk.overlap_tokens}")
        
        # Metadata
        metadata = chunk.metadata
        print(f"Token Count: {metadata.get('token_count', 0)}")
        print(f"Sentence Count: {metadata.get('sentence_count', 0)}")
        print(f"Character Count: {metadata.get('character_count', 0)}")
        print(f"Contains Numbers: {metadata.get('contains_numbers', False)}")
        print(f"Contains Measurements: {metadata.get('contains_measurements', False)}")
        
        # Content preview
        content_preview = chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content
        print(f"Content Preview: {content_preview}")
        print()
    
    # Display statistics
    stats = chunker.get_chunk_statistics(chunks)
    print("=== Chunking Statistics ===")
    print(f"Total Chunks: {stats['total_chunks']}")
    print(f"Average Tokens per Chunk: {stats['avg_tokens_per_chunk']:.1f}")
    print(f"Token Range: {stats['min_tokens']} - {stats['max_tokens']}")
    print(f"Total Tokens: {stats['total_tokens']}")
    print(f"Total Overlap Tokens: {stats['overlap_tokens']}")
    print(f"Categories: {', '.join(stats['categories'])}")
    print()
    
    # Validate chunks
    validation = chunker.validate_chunks(chunks)
    print("=== Validation Results ===")
    print(f"Valid: {validation['is_valid']}")
    if validation['issues']:
        print("Issues:")
        for issue in validation['issues']:
            print(f"  - {issue}")
    else:
        print("No issues found - all chunks are valid!")
    print()
    
    # Demonstrate chunk content overlap
    if len(chunks) > 1:
        print("=== Overlap Demonstration ===")
        print("Last 100 characters of Chunk 1:")
        print(f"'{chunks[0].content[-100:]}'")
        print()
        print("First 100 characters of Chunk 2:")
        print(f"'{chunks[1].content[:100]}'")
        print()
        
        # Find common words to show overlap
        chunk1_words = set(chunks[0].content.lower().split()[-20:])
        chunk2_words = set(chunks[1].content.lower().split()[:20])
        common_words = chunk1_words & chunk2_words
        
        if common_words:
            print(f"Common words in overlap region: {', '.join(sorted(common_words))}")
        print()
    
    print("=== Demo Complete ===")
    print("The DocumentChunker successfully:")
    print("✓ Split the document into manageable chunks")
    print("✓ Maintained proper token limits")
    print("✓ Preserved sentence boundaries")
    print("✓ Created meaningful overlaps between chunks")
    print("✓ Extracted comprehensive metadata")
    print("✓ Validated chunk quality and consistency")


if __name__ == "__main__":
    main()