#!/usr/bin/env python3
"""
Debug script to test extraction with improved patterns
"""

import os
import sys
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

from agents.entity_agent import EntityExtractionAgent

# Test with realistic Aadhaar OCR text variations
test_cases = [
    {
        "name": "Standard Aadhaar",
        "text": """UNIQUE IDENTIFICATION AUTHORITY OF INDIA
AADHAAR

Name: Rajesh Kumar
Father Name: Ramesh Kumar
Date of Birth: 15/06/1985
Gender: Male
Aadhaar Number: 4532 1098 7654
Address: 123 Main Street, Mumbai
PIN Code: 400001
District: Mumbai
State: Maharashtra
"""
    },
    {
        "name": "Income Certificate Format",
        "text": """INCOME CERTIFICATE

Name: Priya Sharma
Father Name: Rajiv Sharma
Date of Birth: 28/03/1992
Gender: Female
Residential Address: Flat 5, Tower B, Bangalore
District: Bangalore
State: Karnataka
PIN Code: 560034
Annual Income: 5,00,000
Occupation: Software Engineer
"""
    },
    {
        "name": "With Aliases and Variations",
        "text": """IDENTIFICATION CARD

Name: Vikram Singh
S/O: Harish Singh
D.O.B: 12/08/1988
Gender: M
Address: 45 Sunset Road, Delhi
PIN: 110001
District: Delhi
State: Delhi
Mobile: 9876543210
"""
    }
]

print("=" * 70)
print("ENTITY EXTRACTION TEST - IMPROVED PATTERNS")
print("=" * 70)

agent = EntityExtractionAgent()

for i, test in enumerate(test_cases, 1):
    print(f"\nTest {i}: {test['name']}")
    print("-" * 70)
    
    entities = agent.extract(test['text'], "aadhaar")
    
    print("\nExtracted Entities:")
    extracted_count = 0
    for key, value in entities.items():
        if value:
            extracted_count += 1
            # Format output nicely
            val_display = str(value)[:50]
            if len(str(value)) > 50:
                val_display += "..."
            print(f"  ✓ {key:.<30} {val_display}")
    
    print(f"\n  Total: {extracted_count} fields extracted")
    print()

print("=" * 70)
print("TEST COMPLETE")
print("=" * 70)
