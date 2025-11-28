
#!/usr/bin/env python3
"""
Test script to verify memory integration works correctly.
Run this to test the backend memory implementation.
"""

import requests
import json
import time

BASE_URL = "http://localhost:8001"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def test_health():
    """Test health endpoint"""
    print_section("1. Testing Health Endpoint")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        result = response.json()
        print(f"✓ Status: {result.get('status')}")
        print(f"✓ Milvus: {result.get('milvus')}")
        print(f"✓ LLM: {result.get('llm')}")
        return True
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        print("\nMake sure backend is running:")
        print("  cd backend_langchain && python api.py")
        return False

def test_clear_memory():
    """Test memory clear endpoint"""
    print_section("2. Testing Memory Clear")
    try:
        response = requests.delete(f"{BASE_URL}/memory/clear", timeout=5)
        result = response.json()
        print(f"✓ {result.get('message')}")
        return True
    except Exception as e:
        print(f"✗ Clear memory failed: {e}")
        return False

def test_get_history_empty():
    """Test getting empty history"""
    print_section("3. Testing Empty History")
    try:
        response = requests.get(f"{BASE_URL}/memory/history", timeout=5)
        result = response.json()
        total = result.get('total_messages', 0)
        print(f"✓ Total messages: {total}")
        if total == 0:
            print("✓ History is empty (as expected)")
            return True
        else:
            print("✗ History should be empty after clear")
            return False
    except Exception as e:
        print(f"✗ Get history failed: {e}")
        return False

def test_query(query_text, expected_memory_count):
    """Test query endpoint and verify memory"""
    print_section(f"4.{expected_memory_count}. Testing Query: '{query_text}'")
    
    # Send query
    try:
        payload = {
            "query": query_text,
            "max_results": 5,
            "include_sources": True
        }
        
        print("Sending query...")
        response = requests.post(
            f"{BASE_URL}/query",
            json=payload,
            timeout=30
        )
        result = response.json()
        
        answer = result.get('answer', '')
        num_sources = result.get('num_sources', 0)
        
        print(f"✓ Got response ({len(answer)} chars)")
        print(f"✓ Sources found: {num_sources}")
        print(f"\nAnswer preview: {answer[:150]}...")
        
        # Check memory was updated
        time.sleep(0.5)  # Give backend time to save
        
        memory_response = requests.get(f"{BASE_URL}/memory/history", timeout=5)
        memory_result = memory_response.json()
        total = memory_result.get('total_messages', 0)
        
        print(f"\n✓ Memory now has: {total} messages")
        
        if total == expected_memory_count:
            print(f"✓ Memory count matches expected: {expected_memory_count}")
            return True
        else:
            print(f"✗ Expected {expected_memory_count} messages, got {total}")
            return False
            
    except Exception as e:
        print(f"✗ Query failed: {e}")
        return False

def test_get_history_with_data():
    """Test getting history with data"""
    print_section("5. Testing History Retrieval")
    try:
        response = requests.get(f"{BASE_URL}/memory/history", timeout=5)
        result = response.json()
        
        history = result.get('history', [])
        total = result.get('total_messages', 0)
        
        print(f"✓ Total messages: {total}")
        print("\nConversation History:")
        print("-" * 60)
        
        for msg in history:
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')
            emoji = "👤" if role == "user" else "🤖"
            print(f"{emoji} {role.upper()}: {content[:80]}...")
        
        return len(history) > 0
        
    except Exception as e:
        print(f"✗ Get history failed: {e}")
        return False

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("  🧪 MEMORY INTEGRATION TEST SUITE")
    print("="*60)
    print("\nThis script tests the backend memory implementation.")
    print("Make sure the backend is running on http://localhost:8001")
    print("\nPress Ctrl+C to stop at any time.")
    
    input("\nPress Enter to start tests...")
    
    results = []
    
    # Test 1: Health check
    results.append(("Health Check", test_health()))
    
    if not results[0][1]:
        print("\n❌ Backend is not running. Please start it first.")
        return
    
    # Test 2: Clear memory
    results.append(("Clear Memory", test_clear_memory()))
    
    # Test 3: Check empty history
    results.append(("Empty History", test_get_history_empty()))
    
    # Test 4: First query
    results.append((
        "First Query",
        test_query("What are quick chicken recipes?", 2)  # user + assistant = 2
    ))
    
    # Test 5: Follow-up query (should use memory!)
    results.append((
        "Follow-up Query",
        test_query("What are the ingredients?", 4)  # 2 previous + 2 new = 4
    ))
    
    # Test 6: Another follow-up
    results.append((
        "Second Follow-up",
        test_query("How long to cook it?", 6)  # 4 previous + 2 new = 6
    ))
    
    # Test 7: Get full history
    results.append(("Full History", test_get_history_with_data()))
    
    # Final summary
    print_section("TEST RESULTS SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n{'='*60}")
    print(f"  Total: {passed}/{total} tests passed")
    print('='*60)
    
    if passed == total:
        print("\n🎉 All tests passed! Memory integration working correctly.")
        print("\nKey observations:")
        print("  • Backend loads conversation history from memory")
        print("  • Follow-up questions work without context from frontend")
        print("  • Memory persists across multiple requests")
        print("  • Clear function works properly")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Check logs above.")
    
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

