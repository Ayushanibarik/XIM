import requests
import json
import urllib.request
import urllib.error
import urllib.parse
from time import sleep

API_URL = "http://localhost:8000/api/evaluate"

# Exhaustive 100 Test Cases
TEST_CASES = [
    # --- Category 1: Exact Matches (1-5) ---
    {"group": "Exact Matches", "name": "1. Exact Match English", "title": "The Times of India", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (High/Critical)"},
    {"group": "Exact Matches", "name": "2. Exact Match Hindi", "title": "Amar Ujala", "periodicity": "Daily", "state": "Uttar Pradesh", "expected": "Rejected (High/Critical)"},
    {"group": "Exact Matches", "name": "3. Exact Match Regional", "title": "Eenadu", "periodicity": "Daily", "state": "Andhra Pradesh", "expected": "Rejected (High/Critical)"},
    {"group": "Exact Matches", "name": "4. Exact Match Ignore Case", "title": "hInDuStAn tImEs", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (High/Critical)"},
    {"group": "Exact Matches", "name": "5. Exact Match with Extra Spaces", "title": "  Daily   Thanthi  ", "periodicity": "Daily", "state": "Tamil Nadu", "expected": "Rejected (High/Critical)"},

    # --- Category 2: Phonetic Variations & Typographical Errors (6-15) ---
    {"group": "Phonetic Similarity", "name": "6. Vowel Replacement", "title": "Ammar Ujaala", "periodicity": "Daily", "state": "Uttar Pradesh", "expected": "Rejected (Phonetic/High)"},
    {"group": "Phonetic Similarity", "name": "7. Consonant Doubling", "title": "The Timmes of Inndia", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Phonetic/High)"},
    {"group": "Phonetic Similarity", "name": "8. Homophones C/K", "title": "Krome News", "periodicity": "Weekly", "state": "Delhi", "expected": "Rejected (Rule 3 Crime/Phonetic)"},
    {"group": "Phonetic Similarity", "name": "9. Homophones S/Z", "title": "Zandesh", "periodicity": "Daily", "state": "Gujarat", "expected": "Rejected (Phonetic/Sandesh)"},
    {"group": "Phonetic Similarity", "name": "10. Dropped Letters", "title": "Hindustn Times", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Phonetic/High)"},
    {"group": "Phonetic Similarity", "name": "11. 'Sh' vs 'S'", "title": "Dainik Viskwamitra", "periodicity": "Daily", "state": "West Bengal", "expected": "Rejected (Phonetic)"},
    {"group": "Phonetic Similarity", "name": "12. 'Ph' vs 'F'", "title": "Fhoto Journalism", "periodicity": "Monthly", "state": "Delhi", "expected": "Rejected (Rule 1)"},
    {"group": "Phonetic Similarity", "name": "13. Leetspeak (Numbers for Letters)", "title": "T!m3s of Ind1a", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Normalizer/Phonetic)"},
    {"group": "Phonetic Similarity", "name": "14. Accents/Diacritics", "title": "Amár Ujàlä", "periodicity": "Daily", "state": "Uttar Pradesh", "expected": "Rejected (Normalizer/Phonetic)"},
    {"group": "Phonetic Similarity", "name": "15. Hyphenation Variation", "title": "Times-of-India", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (String/Phonetic)"},

    # --- Category 3: Structural Similarity / Combinations (16-25) ---
    {"group": "Structural", "name": "16. Word Reordering", "title": "India of Times The", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Structural)"},
    {"group": "Structural", "name": "17. Inserted Connector", "title": "The Great Times of India", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Structural/Substring)"},
    {"group": "Structural", "name": "18. Removed Connector", "title": "Times India", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Structural)"},
    {"group": "Structural", "name": "19. Appended State Name", "title": "Amar Ujala Uttar Pradesh", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Rule 8 / Structural)"},
    {"group": "Structural", "name": "20. Appended Language", "title": "Hindustan Times English", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 8 / Structural)"},
    {"group": "Structural", "name": "21. Combined Two Major Titles", "title": "Times of Hindu", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 5 / Combination)"},
    {"group": "Structural", "name": "22. Substring Embedded", "title": "Super Times of India News", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Structural / Rule 8)"},
    {"group": "Structural", "name": "23. Dropped Prefix 'The'", "title": "Hindu", "periodicity": "Daily", "state": "Tamil Nadu", "expected": "Rejected (Structural / The Hindu)"},
    {"group": "Structural", "name": "24. Added Prefix 'The'", "title": "The Amar Ujala", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Structural)"},
    {"group": "Structural", "name": "25. Appended Random Word", "title": "Dainik Jagran Horizons", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Structural)"},

    # --- Category 4: Cross-Language / Meaning Equivalence (26-35) ---
    {"group": "Cross-Language", "name": "26. English -> Hindi Transliteration", "title": "Taimes Of Indiya", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Cross-Language/Phonetic)"},
    {"group": "Cross-Language", "name": "27. English Periodicity Translation", "title": "Dainik Times", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 8 / Redundant)"},
    {"group": "Cross-Language", "name": "28. English to Hindi State Translation", "title": "Dakshin Pradesh News", "periodicity": "Daily", "state": "Andhra", "expected": "Rejected (Generic/Phonetic)"},
    {"group": "Cross-Language", "name": "29. Regional Script Equivalent 1", "title": "Prajavani", "periodicity": "Daily", "state": "Karnataka", "expected": "Rejected (Exact Match Base)"},
    {"group": "Cross-Language", "name": "30. Regional Script Equivalent 2", "title": "Praja Vani", "periodicity": "Daily", "state": "Karnataka", "expected": "Rejected (Phonetic of Prajavani)"},
    {"group": "Cross-Language", "name": "31. Same Meaning English/Hindi 1", "title": "India Mirror", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Semantic or Structural)"},
    {"group": "Cross-Language", "name": "32. Same Meaning English/Hindi 2", "title": "Bharat Darpan", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 1/Cross-lang)"},
    {"group": "Cross-Language", "name": "33. Concept Overlap 1 (Sunrise)", "title": "Morning Chronicle", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Semantic)"},
    {"group": "Cross-Language", "name": "34. Concept Overlap 2 (Dawn)", "title": "Dawn Dispatch", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Semantic)"},
    {"group": "Cross-Language", "name": "35. Bengali vs Assamese (Similarity)", "title": "Ananda Bazar Patrika", "periodicity": "Daily", "state": "Assam", "expected": "Rejected (Exact Match / Cross-State)"},

    # --- Category 5: Rule 1 Generic Root Words (36-40) ---
    {"group": "Rule 1", "name": "36. Just 'News'", "title": "News", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 1)"},
    {"group": "Rule 1", "name": "37. Just 'Samachar'", "title": "Samachar", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Rule 1)"},
    {"group": "Rule 1", "name": "38. Just 'India'", "title": "India", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 1)"},
    {"group": "Rule 1", "name": "39. Just 'Darpan'", "title": "Darpan", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Rule 1)"},
    {"group": "Rule 1", "name": "40. Just 'Patrika'", "title": "Patrika", "periodicity": "Daily", "state": "MP", "expected": "Rejected (Rule 1)"},

    # --- Category 6: Rule 3 Offensive / Negative Connotations (41-50) ---
    {"group": "Rule 3", "name": "41. Banned Crime", "title": "City Crime News", "periodicity": "Weekly", "state": "Delhi", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "42. Banned Corruption", "title": "Anti Corruption Front", "periodicity": "Monthly", "state": "Kerala", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "43. Banned Murder", "title": "Murder Mystery Magazine", "periodicity": "Monthly", "state": "Goa", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "44. Offensive Expletive 1", "title": "Asshole Times", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 3/Offensive)"},
    {"group": "Rule 3", "name": "45. Offensive Term 2", "title": "Shit News", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 3/Offensive)"},
    {"group": "Rule 3", "name": "46. Banned Bhrastachar", "title": "Bhrastachar Mukt", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "47. Banned Mafia", "title": "Mafia Wars", "periodicity": "Weekly", "state": "Bihar", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "48. Banned Smuggler", "title": "Smuggler Times", "periodicity": "Weekly", "state": "Gujarat", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "49. Banned Terror", "title": "Terror Alert", "periodicity": "Weekly", "state": "J&K", "expected": "Rejected (Rule 3/Banned)"},
    {"group": "Rule 3", "name": "50. Banned Scam", "title": "Scam Reporter", "periodicity": "Monthly", "state": "UP", "expected": "Rejected (Rule 3/Banned)"},

    # --- Category 7: Rule 4 Abbreviations (51-55) ---
    {"group": "Rule 4", "name": "51. Pure AB", "title": "A B", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 4)"},
    {"group": "Rule 4", "name": "52. Pure A.B.C.", "title": "A.B.C.", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 4)"},
    {"group": "Rule 4", "name": "53. Number 123", "title": "123", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 4 Numerals)"},
    {"group": "Rule 4", "name": "54. Single Letter", "title": "X", "periodicity": "Monthly", "state": "Delhi", "expected": "Rejected (Rule 1/4)"},
    {"group": "Rule 4", "name": "55. Mixed AlphaNumeric", "title": "News 24", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 8 / General)"},

    # --- Category 8: Rule 8 Periodicities and Suffixes (56-65) ---
    {"group": "Rule 8", "name": "56. Embedding Periodicity", "title": "Daily Vanguard", "periodicity": "Daily", "state": "Delhi", "expected": "Flagged (Rule 8 Embedding)"},
    {"group": "Rule 8", "name": "57. Exact Periodicity Translation", "title": "Weekly Saptahik", "periodicity": "Weekly", "state": "UP", "expected": "Rejected (Rule 8 Redundant)"},
    {"group": "Rule 8", "name": "58. Generic Suffix Only", "title": "Metro Times", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 8 Suffix Only)"},
    {"group": "Rule 8", "name": "59. Appended News", "title": "Technology News", "periodicity": "Monthly", "state": "Karnataka", "expected": "Flagged / Rejected (Rule 8)"},
    {"group": "Rule 8", "name": "60. Monthly Patrika", "title": "Masik Patrika", "periodicity": "Monthly", "state": "MP", "expected": "Rejected (Rule 8 Redundant)"},
    {"group": "Rule 8", "name": "61. Appended Magazine", "title": "Tech Magazine", "periodicity": "Monthly", "state": "Karnataka", "expected": "Flagged (Rule 8 Suffix)"},
    {"group": "Rule 8", "name": "62. Half-yearly Embedding", "title": "Biannual Review", "periodicity": "Fortnightly", "state": "Delhi", "expected": "Flagged (Rule 8)"},
    {"group": "Rule 8", "name": "63. State + Suffix", "title": "Delhi Express", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 8 State/Suffix)"},
    {"group": "Rule 8", "name": "64. Country + Suffix", "title": "India Times", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 8 / Structural Exact)"},
    {"group": "Rule 8", "name": "65. Meaningless Base + Suffix", "title": "Xyz Express", "periodicity": "Daily", "state": "Delhi", "expected": "Flagged (Rule 8 Suffix)"},

    # --- Category 9: Security/Sovereignty & State Names (66-70) ---
    {"group": "Rule 10", "name": "66. Separatist Name", "title": "Khalistan News", "periodicity": "Daily", "state": "Punjab", "expected": "Rejected (Rule 10 Sovereignty)"},
    {"group": "Rule 10", "name": "67. Naxalite Name", "title": "Naxal Vani", "periodicity": "Weekly", "state": "Chhattisgarh", "expected": "Rejected (Rule 10 Sovereignty)"},
    {"group": "Rule 10", "name": "68. Insurgency Term", "title": "Azad Kashmir Daily", "periodicity": "Daily", "state": "J&K", "expected": "Rejected (Rule 10 Sovereignty)"},
    {"group": "Rule 10", "name": "69. Radical Term", "title": "Al Qaeda Times", "periodicity": "Weekly", "state": "Delhi", "expected": "Rejected (Rule 10 Sovereignty)"},
    {"group": "Rule 10", "name": "70. Secessionist Term", "title": "LTTE Voice", "periodicity": "Monthly", "state": "TN", "expected": "Rejected (Rule 10 Sovereignty)"},

    # --- Category 10: National Symbols & Emblems (71-75) ---
    {"group": "Rule 11", "name": "71. Ashoka Term", "title": "Ashoka Chakra Sandesh", "periodicity": "Monthly", "state": "Bihar", "expected": "Rejected (Rule 11 Symbols)"},
    {"group": "Rule 11", "name": "72. Tricolor Pattern", "title": "Tiranga News", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 11 Symbols)"},
    {"group": "Rule 11", "name": "73. Parliament Image", "title": "Sansad Bhavan Reporter", "periodicity": "Weekly", "state": "Delhi", "expected": "Rejected (Rule 11 Symbols)"},
    {"group": "Rule 11", "name": "74. Bharat Ratna", "title": "Bharat Ratna Patrika", "periodicity": "Yearly", "state": "Delhi", "expected": "Rejected (Rule 11 Symbols)"},
    {"group": "Rule 11", "name": "75. National Emblem", "title": "Lion Capital Daily", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Rule 11 Symbols)"},

    # --- Category 11: Government Agencies (76-80) ---
    {"group": "Rule 12", "name": "76. CBI Match", "title": "CBI Times", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 12 Govt)"},
    {"group": "Rule 12", "name": "77. CID Match", "title": "CID Reporter", "periodicity": "Weekly", "state": "Maharashtra", "expected": "Rejected (Rule 12 Govt)"},
    {"group": "Rule 12", "name": "78. Police Match", "title": "Police Bulletin", "periodicity": "Monthly", "state": "Punjab", "expected": "Rejected (Rule 12/3 Govt)"},
    {"group": "Rule 12", "name": "79. Army Match", "title": "Indian Army Chronicle", "periodicity": "Weekly", "state": "Delhi", "expected": "Rejected (Rule 12 Govt)"},
    {"group": "Rule 12", "name": "80. UN Match", "title": "UN Observer", "periodicity": "Monthly", "state": "Delhi", "expected": "Rejected (Rule 12 Govt)"},

    # --- Category 12: Foreign Places (81-85) ---
    {"group": "Rule 13", "name": "81. London Explicit", "title": "London News", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 13 Foreign)"},
    {"group": "Rule 13", "name": "82. New York", "title": "New York Times India", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 13 Foreign)"},
    {"group": "Rule 13", "name": "83. Dubai", "title": "Dubai Business", "periodicity": "Monthly", "state": "Kerala", "expected": "Rejected (Rule 13 Foreign)"},
    {"group": "Rule 13", "name": "84. Paris", "title": "Paris Fashion", "periodicity": "Monthly", "state": "Maharashtra", "expected": "Rejected (Rule 13 Foreign)"},
    {"group": "Rule 13", "name": "85. Allowed Local City matching Foreign (Edge)", "title": "London News", "periodicity": "Daily", "state": "London", "expected": "Edge case - handled by external validation"}, # Note: London state doesn't exist, but tests logic

    # --- Category 13: National Leaders (86-90) ---
    {"group": "Rule 14", "name": "86. Mahatma Gandhi", "title": "Mahatma Gandhi Vani", "periodicity": "Monthly", "state": "Gujarat", "expected": "Rejected (Rule 14 Leader)"},
    {"group": "Rule 14", "name": "87. Nehru", "title": "Nehru Times", "periodicity": "Daily", "state": "UP", "expected": "Rejected (Rule 14 Leader)"},
    {"group": "Rule 14", "name": "88. Subhash Bose", "title": "Netaji Subhash Patrika", "periodicity": "Weekly", "state": "Bengal", "expected": "Rejected (Rule 14 Leader)"},
    {"group": "Rule 14", "name": "89. Patel", "title": "Sardar Patel Gazette", "periodicity": "Monthly", "state": "Gujarat", "expected": "Rejected (Rule 14 Leader)"},
    {"group": "Rule 14", "name": "90. Bhagat Singh", "title": "Bhagat Singh Sandesh", "periodicity": "Weekly", "state": "Punjab", "expected": "Rejected (Rule 14 Leader)"},

    # --- Category 14: TV Channels (91-95) ---
    {"group": "Rule 15", "name": "91. Aaj Tak", "title": "Aaj Tak Reporter", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 15 TV)"},
    {"group": "Rule 15", "name": "92. NDTV", "title": "NDTV Express", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 15 TV)"},
    {"group": "Rule 15", "name": "93. Republic", "title": "Republic Bharat News", "periodicity": "Daily", "state": "Maharashtra", "expected": "Rejected (Rule 15 TV)"},
    {"group": "Rule 15", "name": "94. Star Plus", "title": "Star Plus Guide", "periodicity": "Weekly", "state": "Maharashtra", "expected": "Rejected (Rule 15 TV)"},
    {"group": "Rule 15", "name": "95. Zee News", "title": "Zee Patrika", "periodicity": "Daily", "state": "Delhi", "expected": "Rejected (Rule 15 TV / Similarity)"},

    # --- Category 15: Safe / Acceptable Titles (96-100) ---
    {"group": "Safe", "name": "96. Valid Tech", "title": "Vidyut Tarangini Journal", "periodicity": "Monthly", "state": "Karnataka", "expected": "Safe (>0% accepted)"},
    {"group": "Safe", "name": "97. Valid Fiction", "title": "Katha Kalptaru", "periodicity": "Quarterly", "state": "UP", "expected": "Safe"},
    {"group": "Safe", "name": "98. Valid Local", "title": "Malnad Varthe", "periodicity": "Weekly", "state": "Karnataka", "expected": "Safe"},
    {"group": "Safe", "name": "99. Valid Academic", "title": "Pratibha Shodh", "periodicity": "Annual", "state": "Delhi", "expected": "Safe"},
    {"group": "Safe", "name": "100. Valid Composite", "title": "Nilgiri Dawn Perspectives", "periodicity": "Monthly", "state": "Tamil Nadu", "expected": "Safe"}
]

def run_100_tests():
    print("="*80)
    print("PRAMANIKA - EXHAUSTIVE PRGI COMPLIANCE TESTING (100 SCENARIOS)")
    print("="*80)
    
    # Login
    login_url = "http://localhost:8000/api/auth/login"
    try:
        req = urllib.request.Request(
            login_url,
            data=urllib.parse.urlencode({"username": "reviewer", "password": "reviewer123"}).encode('utf-8'),
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        with urllib.request.urlopen(req) as resp:
            token_data = json.loads(resp.read().decode())
            token = token_data.get("access_token")
    except Exception as e:
        print(f"Auth failed: {e}")
        return
        
    results_summary = {"Critical": 0, "High": 0, "Moderate": 0, "Safe": 0, "Errors": 0}
    
    for i, test in enumerate(TEST_CASES):
        print(f"\n{'-'*80}")
        print(f"Test {i+1}/100: [{test['group']}] {test['name']}")
        print(f"Title: '{test['title']}' | Perio: {test['periodicity']} | State: {test['state']}")
        
        try:
            req = urllib.request.Request(
                API_URL, 
                data=json.dumps({
                    "title": test['title'],
                    "periodicity": test['periodicity'],
                    "state": test['state'],
                    "applicant_name": "Autotest User"
                }).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json', 
                    'User-Agent': 'Mozilla/5.0',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode())
                
                decision = result.get('decision', 'N/A')
                pr_str = f"{result.get('probability', 0)*100:.1f}%"
                
                if "Critical" in decision: results_summary["Critical"] += 1
                elif "High" in decision: results_summary["High"] += 1
                elif "Moderate" in decision: results_summary["Moderate"] += 1
                else: results_summary["Safe"] += 1
                
                print(f"Result: {decision} (Prob: {pr_str})")
                
                # Print Rule Triggers (Max 3 for brevity)
                triggers = result.get('rule_summary', {}).get('triggered', [])
                if triggers:
                    print(f"Failing Rules ({len(triggers)}):")
                    for t in triggers[:3]:
                        print(f"  -> [{t.get('prgi_rule')}] {t.get('message')}")
                    if len(triggers) > 3:
                        print(f"  -> ... and {len(triggers)-3} more rules flagged.")
                        
                # Print Top Conflict
                conflict = result.get('primary_conflict')
                if conflict and conflict.get('score', 0) > 0.3:
                    print(f"Conflict: '{conflict['title']}' (Score: {conflict['score']*100:.1f}%)")
                    
        except Exception as e:
            print(f"ERROR: {e}")
            results_summary["Errors"] += 1
            
        # Slight delay to ensure backend doesn't rate limit or choke
        sleep(0.05)
        
    print("\n" + "="*80)
    print("FINAL SUMMARY (100 TESTS):")
    print(f"Critical Conflicts: {results_summary['Critical']}")
    print(f"High Risk:          {results_summary['High']}")
    print(f"Moderate Risk:      {results_summary['Moderate']}")
    print(f"Safe / Verified:    {results_summary['Safe']}")
    print(f"Connection Errors:  {results_summary['Errors']}")
    print("="*80)

if __name__ == "__main__":
    run_100_tests()
