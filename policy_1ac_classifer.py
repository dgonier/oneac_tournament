import os
import random
import math
import re
import asyncio
import logging
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Literal, Any
from dataclasses import dataclass
from datetime import datetime

# Document processing
from docx import Document
import dspy
from pydantic import BaseModel, Field
import requests

# Import the gpt-researcher scraper infrastructure
from gpt_researcher.scraper.scraper import Scraper
from gpt_researcher.utils.workers import WorkerPool

# =============================================================================
# POLICY 1AC CLASSIFICATION SYSTEM
# =============================================================================

class Policy1ACClassificationSchema(BaseModel):
    """Comprehensive schema for classifying Policy 1ACs"""
    
    # PRIMARY STRATEGIC APPROACH
    strategic_approach: Literal[
        "Traditional Policy",
        "Kritik Aff", 
        "Soft-Left"
    ]
    
    # FIAT RELATIONSHIP
    fiat_usage: Literal[
        "Traditional instrumental fiat",
        "Reject instrumental fiat",
        "Alternative instrumental fiat"
    ]
    
    # VALUE FRAMEWORK
    primary_value_framework: Literal[
        "Utilitarianism/Cost-benefit",
        "Deontology/Rights-based",
        "Standpoint epistemology",
        "Critical epistemology",
        "Virtue ethics",
        "Care ethics",
        "Environmental ethics",
        "Indigenous epistemologies",
        "Other alternative framework"
    ]
    
    # For Traditional Policy cases:
    traditional_only_policy_advantages: Optional[List[Literal[
        "Economy/GDP Growth",
        "Hegemony/Military Power",
        "Nuclear War Prevention", 
        "Climate Change/Environment",
        "Terrorism Prevention",
        "Disease/Pandemic Prevention",
        "Space Colonization/Asteroid Defense",
        "AI Risk/Technological Catastrophe",
        "Biodiversity/Extinction",
        "Resource Depletion",
        "International Cooperation",
        "Democracy/Governance",
        "Human Rights/Atrocities Prevention",
        "Structural Violence Reduction",
        "Education/Innovation",
        "Healthcare/Public Health",
        "Poverty/Development",
        "Immigration/Refugee Protection",
        "Criminal Justice Reform",
        "Infrastructure/Modernization",
        "Other Existential Risk"
    ]]] = Field(None, max_items=4)
    
    other_traditional_only_policy_advantage_types: Optional[List[str]] = Field(
        None, description="Other policy advantage types not listed above"
    )
    
    # For Kritik Affs:
    kritik_aff_only_systems_critiqued: Optional[List[Literal[
        "Capitalism/Neoliberalism",
        "Settler Colonialism",
        "Anti-Blackness/White Supremacy",
        "Heteropatriarchy/Gender Binary",
        "Ableism/Normalcy",
        "Anthropocentrism/Speciesism",
        "Security Logic/Militarism",
        "State Power/Sovereignty",
        "Western Epistemology/Rationalism",
        "Biopower/Biopolitics",
        "Techno-rationality",
        "Legal System/Legalism",
        "Academic Discourse",
        "Development/Modernization",
        "Time/Temporality",
        "Space/Geography",
        "Technology/Digitalization",
        "Bureaucracy/Administration",
        "Competition/Meritocracy",
        "Nationalism/Statism",
        "Other"
    ]]] = Field(None, max_items=4)
    
    kritik_aff_only_epistemic_method: Optional[List[Literal[
        "Performance/Embodiment",
        "Narrative/Storytelling", 
        "Deconstruction/Genealogy",
        "Affective/Emotional Appeal",
        "Poetics/Aesthetic Disruption",
        "Silence/Refusal",
        "Prefigurative Politics",
        "Counter-hegemonic Discourse",
        "Materialist Analysis",
        "Intersectional Analysis",
        "Autoethnography",
        "Collective Testimony",
        "Ritual/Ceremony",
        "Direct Action/Protest",
        "Community Organizing",
        "Consciousness Raising",
        "Other"
    ]]] = Field(None, max_items=3)
    
    # For Soft-Left:
    soft_left_only_institutional_reform_type: Optional[List[Literal[
        "Reformist incrementalism",
        "Transformative justice",
        "Restorative approach",
        "Rights expansion",
        "Deliberative democracy",
        "Community-based solutions",
        "Other"
    ]]] = Field(None, max_items=2)
    
    # UNIVERSAL FIELDS (apply to all)
    relationship_to_resolution: Literal[
        "Direct topical advocacy",
        "Critical affirmation",
        "Impact turn the resolution",
        "Reject the resolution",
        "Problematize the resolution"
    ]
    
    evidence_style: Literal[
        "Traditional cards/evidence",
        "Mixed traditional and critical",
        "Primarily critical scholarship",
        "Personal narrative/experience",
        "Performance/Aesthetic"
    ]
    
    topicality_strategy: Literal[
        "Clearly topical - no T issues",
        "Potentially vulnerable but defendable",
        "Intentionally on the margins",
        "Anti-topical by design",
        "Topicality irrelevant to approach"
    ]
    
    judge_adaptation_level: Literal[
        "High flexibility",
        "Moderate flexibility",
        "Committed to approach"
    ]
    
    notes: Optional[str] = None
    
    case_specific_innovations: Optional[str] = Field(
        None, 
        description="Unique elements or innovations specific to this case"
    )
    
    classification_confidence: Literal[
        "High - clear fit",
        "Medium - mostly fits",
        "Low - ambiguous",
        "Contested - debatable classification"
    ] = "Medium - mostly fits"

class EvidenceValidation(BaseModel):
    """Evidence validation request schema"""
    url: str = Field(description="The URL of the evidence")
    sentence: str = Field(description="The sentence of the evidence")

class Policy1ACClassifier(dspy.Signature):
    """Classify 1AC speeches and extract evidence for validation"""
    
    speech: str = dspy.InputField(description="The 1AC speech to classify")
    definitions: dict = dspy.InputField(description="The definitions of the classification schema")
    classification: Policy1ACClassificationSchema = dspy.OutputField(description="The classification of the 1AC speech")
    evidence_validation: List[EvidenceValidation] = dspy.OutputField(description="Evidence to validate from the speech")

class Policy1ACClassifierTool(dspy.Module):
    """Tool for classifying 1AC speeches into policy 1AC classifications"""
    
    def __init__(self):
        super().__init__()
        self.name = 'policy_1ac_classifier'
        self.classifier = dspy.ChainOfThought(Policy1ACClassifier)
        
        self.definitions = {
            'fiat': {
                'Traditional instrumental fiat': 'The affirmative imagines the plan is enacted by the specified agent and debates proceed from that assumption. Fiat is treated as a tool for comparison - "should we do X?" rather than "will we do X?"',
                'Reject instrumental fiat': 'The affirmative refuses to imagine governmental implementation, arguing that such imagination reifies oppressive structures or distances debaters from their actual agency. They focus on what they can do in the round itself.',
                'Alternative instrumental fiat': 'The affirmative uses fiat but reimagines how it functions - perhaps defending multiple actors, conditional implementation, or utopian speculation while still defending some form of institutional change.',
            },
            'strategic_approach': {
                'Traditional Policy': 'The affirmative defends a specific policy action taken by the governmental actor specified in the resolution (usually the USFG). They present a plan text and defend its desirability through impact calculus - weighing magnitude, timeframe, and probability of their advantages against potential disadvantages. Success is measured through net benefits and utilitarian outcomes.',
                'Kritik Aff': 'The affirmative rejects defending governmental action and instead critiques underlying assumptions, power structures, or epistemologies related to the resolution. Rather than imagining they are the government, they act from their position as debaters/students/individuals to challenge dominant paradigms. They typically don\'t defend implementation of a policy but rather defend their method of engagement, discourse, or performance within the debate space itself.',
                'Soft-Left': 'The affirmative defends governmental action through a plan text but explicitly rejects utilitarian framing. Instead, they prioritize alternative ethical frameworks (deontology, care ethics, standpoint epistemology, etc.) and often focus on structural violence, rights, or justice-based impacts that resist quantification. They maintain institutional action while challenging the value systems those institutions typically employ.',
            },
        }
        
    def forward(self, speech: str):
        return self.classifier(speech=speech, definitions=self.definitions)

# =============================================================================
# EVIDENCE VALIDATION SYSTEM
# =============================================================================

@dataclass
class ValidationResult:
    """Result of evidence validation"""
    url: str
    sentence: str
    found: bool
    match_type: str  # "exact", "partial", "paraphrase", "not_found", "error"
    confidence: float  # 0.0 to 1.0
    context_snippet: Optional[str] = None
    error_message: Optional[str] = None

class EvidenceValidator:
    """Validates evidence citations by fetching source URLs and checking for quoted content"""
    
    def __init__(self, user_agent: str = "EvidenceValidator/1.0", max_workers: int = 3):
        self.user_agent = user_agent
        self.max_workers = max_workers
        self.logger = logging.getLogger(__name__)
    
    async def validate_evidence_list(self, evidence_list: List[EvidenceValidation], 
                                     scraper_type: str = "auto") -> List[ValidationResult]:
        """Validate a list of evidence citations"""
        if not evidence_list:
            return []
            
        # Extract URLs for batch processing
        urls = [evidence.url for evidence in evidence_list]
        
        try:
            # Create worker pool for concurrent scraping
            worker_pool = WorkerPool(max_workers=self.max_workers)
            
            # Auto-detect scraper type based on URLs if not specified
            if scraper_type == "auto":
                scraper_type = self._detect_scraper_type(urls)
            
            # Initialize scraper with gpt-researcher infrastructure
            scraper = Scraper(
                urls=urls,
                user_agent=self.user_agent,
                scraper=scraper_type,
                worker_pool=worker_pool
            )
            
            # Scrape all URLs concurrently
            self.logger.info(f"Scraping {len(urls)} URLs using {scraper_type} scraper for evidence validation...")
            scraped_results = await scraper.run()
            
            # Create mapping of URL to scraped content
            url_content_map = {}
            for result in scraped_results:
                if result.get('raw_content'):
                    url_content_map[result['url']] = {
                        'content': result['raw_content'],
                        'title': result.get('title', ''),
                        'full_text': result.get('full_text', result['raw_content'])
                    }
            
            # Validate each piece of evidence
            validation_results = []
            for evidence in evidence_list:
                if evidence.url in url_content_map:
                    result = self._validate_against_content(evidence, url_content_map[evidence.url])
                else:
                    result = ValidationResult(
                        url=evidence.url,
                        sentence=evidence.sentence,
                        found=False,
                        match_type="not_found",
                        confidence=0.0,
                        error_message="Failed to retrieve content from URL"
                    )
                validation_results.append(result)
            
            return validation_results
            
        except Exception as e:
            self.logger.error(f"Error during batch evidence validation: {str(e)}")
            return [ValidationResult(
                url=evidence.url,
                sentence=evidence.sentence,
                found=False,
                match_type="error",
                confidence=0.0,
                error_message=f"Batch validation failed: {str(e)}"
            ) for evidence in evidence_list]
    
    def _detect_scraper_type(self, urls: List[str]) -> str:
        """Auto-detect the best scraper type based on URL patterns"""
        pdf_count = sum(1 for url in urls if url.lower().endswith('.pdf'))
        arxiv_count = sum(1 for url in urls if 'arxiv.org' in url.lower())
        
        if pdf_count > len(urls) * 0.5:
            return "pdf"
        elif arxiv_count > len(urls) * 0.5:
            return "arxiv"
        else:
            return "bs"  # Default to BeautifulSoup for general web content
    
    def _validate_against_content(self, evidence: EvidenceValidation, scraped_data: Dict) -> ValidationResult:
        """Validate a single piece of evidence against scraped content"""
        try:
            content = scraped_data['content']
            
            if not content or len(content.strip()) < 50:
                return ValidationResult(
                    url=evidence.url,
                    sentence=evidence.sentence,
                    found=False,
                    match_type="not_found",
                    confidence=0.0,
                    error_message="Content too short or empty after scraping"
                )
            
            # Check for exact match
            exact_match = self._find_exact_match(content, evidence.sentence)
            if exact_match:
                return ValidationResult(
                    url=evidence.url,
                    sentence=evidence.sentence,
                    found=True,
                    match_type="exact",
                    confidence=1.0,
                    context_snippet=exact_match
                )
            
            # Check for partial match
            partial_match = self._find_partial_match(content, evidence.sentence)
            if partial_match:
                return ValidationResult(
                    url=evidence.url,
                    sentence=evidence.sentence,
                    found=True,
                    match_type="partial",
                    confidence=partial_match['confidence'],
                    context_snippet=partial_match['snippet']
                )
            
            # Check for paraphrase/semantic match
            paraphrase_match = self._find_paraphrase_match(content, evidence.sentence)
            if paraphrase_match:
                return ValidationResult(
                    url=evidence.url,
                    sentence=evidence.sentence,
                    found=True,
                    match_type="paraphrase",
                    confidence=paraphrase_match['confidence'],
                    context_snippet=paraphrase_match['snippet']
                )
            
            # No match found
            return ValidationResult(
                url=evidence.url,
                sentence=evidence.sentence,
                found=False,
                match_type="not_found",
                confidence=0.0,
                context_snippet=self._get_sample_content(content)
            )
            
        except Exception as e:
            return ValidationResult(
                url=evidence.url,
                sentence=evidence.sentence,
                found=False,
                match_type="error",
                confidence=0.0,
                error_message=str(e)
            )
    
    def _find_exact_match(self, content: str, sentence: str) -> Optional[str]:
        """Look for exact match of sentence in content"""
        clean_sentence = self._clean_text(sentence)
        clean_content = self._clean_text(content)
        
        if clean_sentence in clean_content:
            start_idx = clean_content.find(clean_sentence)
            context_start = max(0, start_idx - 200)
            context_end = min(len(clean_content), start_idx + len(clean_sentence) + 200)
            return clean_content[context_start:context_end]
        
        return None
    
    def _find_partial_match(self, content: str, sentence: str) -> Optional[Dict]:
        """Look for partial matches by breaking sentence into chunks"""
        sentence_words = self._clean_text(sentence).split()
        content_text = self._clean_text(content)
        
        best_match = {"length": 0, "snippet": "", "confidence": 0.0}
        
        for i in range(len(sentence_words)):
            for j in range(i + 3, len(sentence_words) + 1):  # Minimum 3-word phrases
                phrase = " ".join(sentence_words[i:j])
                if phrase in content_text:
                    match_length = j - i
                    if match_length > best_match["length"]:
                        phrase_idx = content_text.find(phrase)
                        context_start = max(0, phrase_idx - 100)
                        context_end = min(len(content_text), phrase_idx + len(phrase) + 100)
                        
                        best_match = {
                            "length": match_length,
                            "snippet": content_text[context_start:context_end],
                            "confidence": min(0.9, match_length / len(sentence_words))
                        }
        
        return best_match if best_match["confidence"] > 0.3 else None
    
    def _find_paraphrase_match(self, content: str, sentence: str) -> Optional[Dict]:
        """Look for semantic/paraphrase matches using keyword overlap"""
        stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", 
                     "for", "of", "with", "by", "is", "are", "was", "were", "been", "be"}
        
        sentence_terms = [word.lower() for word in re.findall(r'\w+', sentence) 
                         if word.lower() not in stop_words and len(word) > 3]
        
        content_sentences = re.split(r'[.!?]+', content)
        best_match = {"overlap": 0, "snippet": "", "confidence": 0.0}
        
        for content_sentence in content_sentences:
            if len(content_sentence.strip()) < 20:
                continue
                
            content_terms = [word.lower() for word in re.findall(r'\w+', content_sentence)
                           if word.lower() not in stop_words and len(word) > 3]
            
            overlap = len(set(sentence_terms) & set(content_terms))
            
            if overlap > best_match["overlap"] and overlap >= len(sentence_terms) * 0.4:
                confidence = min(0.8, overlap / len(sentence_terms))
                best_match = {
                    "overlap": overlap,
                    "snippet": content_sentence.strip(),
                    "confidence": confidence
                }
        
        return best_match if best_match["confidence"] > 0.4 else None
    
    def _clean_text(self, text: str) -> str:
        """Clean text by removing extra whitespace and normalizing punctuation"""
        cleaned = re.sub(r'\s+', ' ', text.strip())
        cleaned = re.sub(r'[""''`]', '"', cleaned)
        return cleaned
    
    def _get_sample_content(self, content: str, max_length: int = 300) -> str:
        """Get a sample of content to show what was actually found"""
        if len(content) <= max_length:
            return content
        return content[:max_length] + "..."

# =============================================================================
# TOURNAMENT RANKING SYSTEM
# =============================================================================

@dataclass
class ProcessedDocument:
    """Container for a processed 1AC document with anonymization for ranking"""
    filename: str
    content: str
    classification: Optional[Policy1ACClassificationSchema] = None
    evidence_validation: Optional[List[ValidationResult]] = None
    processing_time: Optional[float] = None
    error_message: Optional[str] = None
    tournament_id: Optional[str] = None  # Anonymous ID for tournament
    elimination_round: Optional[int] = None  # Track which round eliminated
    final_rank: Optional[int] = None  # Final ranking position
    ranking_history: Optional[List[Dict[str, Any]]] = None  # Detailed scores from each round

class CaseRanking(BaseModel):
    """Individual case ranking with detailed scores"""
    case_id: str = Field(description="Anonymous case identifier")
    rank: int = Field(description="Rank within the group (1 = best)")
    overall_score: float = Field(description="Overall quality score (0-100)")
    
    # Detailed component scores
    argumentation_strength: float = Field(description="Argumentation strength score (0-100)")
    evidence_quality: float = Field(description="Evidence quality score (0-100)")
    strategic_coherence: float = Field(description="Strategic coherence score (0-100)")
    innovation_uniqueness: float = Field(description="Innovation and uniqueness score (0-100)")
    competitive_viability: float = Field(description="Competitive viability score (0-100)")
    
    detailed_reasoning: str = Field(description="Detailed explanation for this case's ranking")
    comparative_notes: str = Field(description="How this case compares to others in the group")

class ComparativeRanking(BaseModel):
    """Schema for ranking a group of 1ACs"""
    case_rankings: List[CaseRanking] = Field(description="Detailed rankings for each case")
    methodology_explanation: str = Field(description="Explanation of ranking methodology used")
    group_comparison_summary: str = Field(description="Overall comparison summary for this group")

class Policy1ACComparativeRanker(dspy.Signature):
    """Rank a group of Policy 1ACs against each other based on quality criteria (pure content analysis)"""
    
    cases: Dict[str, str] = dspy.InputField(description="Dictionary mapping anonymous case IDs to raw case content")
    ranking_criteria: str = dspy.InputField(description="Criteria for comparative ranking")
    group_size: int = dspy.InputField(description="Number of cases being ranked")
    
    ranking: ComparativeRanking = dspy.OutputField(description="Comparative ranking with detailed scores and justification")

class DocumentProcessor:
    """Extract text content from DOCX files"""
    
    @staticmethod
    def extract_text_from_docx(file_path: str) -> str:
        """Extract text content from a DOCX file"""
        try:
            doc = Document(file_path)
            text_content = []
            
            # Extract paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # Extract table content
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_content.append(cell.text)
            
            return '\n'.join(text_content)
            
        except Exception as e:
            raise Exception(f"Error extracting text from {file_path}: {str(e)}")
    
    @staticmethod
    def process_folder(folder_path: str) -> List[ProcessedDocument]:
        """Process all DOCX files in a folder"""
        folder = Path(folder_path)
        if not folder.exists():
            raise FileNotFoundError(f"Folder {folder_path} does not exist")
        
        processed_docs = []
        
        for file_path in folder.glob("*.docx"):
            # Skip temporary files
            if file_path.name.startswith('~$'):
                continue
                
            try:
                content = DocumentProcessor.extract_text_from_docx(str(file_path))
                processed_doc = ProcessedDocument(
                    filename=file_path.name,
                    content=content
                )
                processed_docs.append(processed_doc)
                
            except Exception as e:
                error_doc = ProcessedDocument(
                    filename=file_path.name,
                    content="",
                    error_message=str(e)
                )
                processed_docs.append(error_doc)
        
        return processed_docs

class TournamentRanker:
    """Tournament-style ranking system for 1ACs using pure content analysis"""

    def __init__(self, workstation: Any, group_size: int = 2):
        self.workstation = workstation
        self.group_size = group_size
        self.ranker = dspy.ChainOfThought(Policy1ACComparativeRanker)
        self.tie_threshold = 2.0  # Scores within 2 points are considered ties
        self.tie_attempts = {}  # Track tie resolution attempts per case
        self.elimination_count = {}  # Track eliminations for double elimination
        self.ranking_criteria = """
Rank these Policy 1ACs based on competitive debate quality criteria:

1. ARGUMENTATION STRENGTH (25%)
- Logical consistency with itself (the argument) and the rest of the case (the other arguments in the case).
- Strong and depth of warrant quality supporting claims.
- Impact development offers a strong path to magnitude time frames and probability calculations
- High degree of external and internal logical coherence in causal reasoning. 
– Syllogistic reasoning provides a coherent reasoning structure.

2. EVIDENCE QUALITY (25%)
- Contains actual sources with surrounding context and exact quotes.
- High Level of Author expertise / When relevant, the recency of the evidence. 
– Evidence length should be at least 2 paragraphs long and always convey the author’s full argumentative intention
- Text is mostly complete to allow readers to understand the full article context (no partial sentences).
- Evidence Validation Scores: a score of 0 suggests all evidence is made up and the cards are not real or were summarized preferentially, 
    a score of 1 suggests evidence is real and the cards are all valid. 
IMPORTANT CAVEAT: The validation process is imperfect. Some cards may be valid, but for other reasons couldnt be verified. However,
a score close to zero is still a strong indicator of made up evidence, a score greater than 0.5 more likely suggests evidence validation processing issues than made up evidence.

3. STRATEGIC COHERENCE (20%) 
– Internal consistency of approach 
– Game theoretic advantage over opponent potential angles of attack. 
- Uniquely valuable for certain judge groups.
- Offers a unique perspective on the topic that explicitly and preemptively disarms the best negative objections

4. INNOVATION & UNIQUENESS (15%)
- Novel arguments or approaches
- Creative strategic positioning
- Differentiation from common cases

5. COMPETITIVE VIABILITY (15%)
- Practical debate round success potential
- Appropriate number of arguments to enable flexibility in the debate round. 
- Difficulty for opponents to answer

Provide detailed reasoning for each ranking decision and comparative analysis.
Focus on which cases would perform better in actual debate rounds.
Rate each component on a 0-100 scale and provide detailed explanations.

Note that in a typical debate round, only the underlined portions of the evidence are read, however you cannot 
see the underlined portions, so you need to consider the entire evidence card when evaluating the evidence quality -
but dont denigrate the 1ac if its too long, as only a small portion of evidence would be read.

        """
    
    def create_anonymous_ids(self, docs: List[ProcessedDocument]) -> None:
        """Assign anonymous tournament IDs to documents"""
        for i, doc in enumerate(docs):
            doc.tournament_id = f"Case_{i+1:03d}"
    
    def create_tournament_groups(self, docs: List[ProcessedDocument]) -> List[List[ProcessedDocument]]:
        """Split documents into groups, preferring same-type pairings to avoid judge bias"""
        # Only include successfully processed documents
        valid_docs = [doc for doc in docs if doc.classification is not None and doc.error_message is None]
        
        # Group documents by strategic approach
        approach_groups = {
            "Traditional Policy": [],
            "Kritik Aff": [],
            "Soft-Left": []
        }
        
        for doc in valid_docs:
            approach = doc.classification.strategic_approach
            if approach in approach_groups:
                approach_groups[approach].append(doc)
        
        # Shuffle within each approach group for randomness
        for approach_list in approach_groups.values():
            random.shuffle(approach_list)
        
        # Create same-type groups first
        groups = []
        
        # Process each approach type
        for approach, docs_list in approach_groups.items():
            if len(docs_list) >= 2:
                print(f"  Creating {approach} groups...")
                for i in range(0, len(docs_list), self.group_size):
                    group = docs_list[i:i + self.group_size]
                    if len(group) >= 2:  # Only include groups with at least 2 cases
                        groups.append(group)
                        print(f"    Group: {', '.join([d.tournament_id for d in group])} - All {approach}")
        
        # Handle any remaining single documents by creating mixed groups if necessary
        remaining = []
        for approach, docs_list in approach_groups.items():
            if len(docs_list) % self.group_size != 0:
                # Get the leftover documents
                leftover_count = len(docs_list) % self.group_size
                if leftover_count == 1:  # Single leftover
                    remaining.append(docs_list[-1])
        
        # If we have remaining docs, create mixed groups
        if len(remaining) >= 2:
            print(f"  Creating mixed group for {len(remaining)} remaining cases...")
            for i in range(0, len(remaining), self.group_size):
                group = remaining[i:i + self.group_size]
                if len(group) >= 2:
                    groups.append(group)
                    approaches = [d.classification.strategic_approach for d in group]
                    print(f"    Mixed group: {', '.join([d.tournament_id for d in group])} - Types: {', '.join(approaches)}")
        
        print(f"  Total groups created: {len(groups)}")
        return groups
    
    def _single_ranking_pass(self, cases: Dict[str, str], pass_number: int) -> Dict:
        """Perform a single ranking pass with the LLM"""
        try:
            # Add a unique seed or variation for each pass to avoid caching
            import time
            ranking_criteria_with_pass = f"{self.ranking_criteria}\n\n[Evaluation Pass #{pass_number} - Timestamp: {time.time()}]"
            
            # Use different temperature for variety and disable caching
            model = pass_number % 2 == 0 and "us.anthropic.claude-opus-4-20250514-v1:0" or "openai/gpt-5"
            model = "us.anthropic.claude-opus-4-20250514-v1:0"
            with dspy.context(lm=dspy.LM(model, max_tokens=20_000, temperature=1), cache=False):
                result = self.ranker(
                    cases=cases,
                    ranking_criteria=ranking_criteria_with_pass,
                    group_size=len(cases)
                )
            
            # Extract scores for this pass
            print(model, result)
            pass_scores = {}
            for case_ranking in result.ranking.case_rankings:
                pass_scores[case_ranking.case_id] = {
                    'rank': case_ranking.rank,
                    'overall_score': case_ranking.overall_score,
                    'argumentation_strength': case_ranking.argumentation_strength,
                    'evidence_quality': case_ranking.evidence_quality,
                    'strategic_coherence': case_ranking.strategic_coherence,
                    'innovation_uniqueness': case_ranking.innovation_uniqueness,
                    'competitive_viability': case_ranking.competitive_viability,
                    'detailed_reasoning': case_ranking.detailed_reasoning,
                    'comparative_notes': case_ranking.comparative_notes,
                    'pass_number': pass_number
                }
            
            return {
                'scores': pass_scores,
                'group_summary': result.ranking.group_comparison_summary
            }
            
        except Exception as e:
            print(f"    Error in ranking pass {pass_number}: {str(e)}")
            return None
    
    def rank_group(self, group: List[ProcessedDocument], round_number: int) -> List[ProcessedDocument]:
        """Rank a group using 3 parallel LLM rankings and average the scores"""
        print(f"  Ranking group of {len(group)} cases with 3 parallel passes...")
        
        # Prepare content WITH evidence validation scores for ranking
        cases = {}
        for doc in group:
            # Calculate evidence validation rate if available
            evidence_validation_rate = 0.0
            if doc.evidence_validation:
                validated = sum(1 for ev in doc.evidence_validation if ev.found)
                total = len(doc.evidence_validation)
                evidence_validation_rate = validated / total if total > 0 else 0.0
            
            # Include validation score in the content for LLM to consider
            content_with_validation = f"[EVIDENCE VALIDATION SCORE: {evidence_validation_rate:.2f}]\n\n{doc.content}"
            cases[doc.tournament_id] = content_with_validation
        
        # Run 3 ranking passes in parallel using threads
        import concurrent.futures
        from statistics import mean, stdev
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            # Submit 3 ranking tasks
            future_to_pass = {
                executor.submit(self._single_ranking_pass, cases, i+1): i+1 
                for i in range(1)
            }
            
            # Collect results
            all_pass_results = []
            for future in concurrent.futures.as_completed(future_to_pass):
                pass_num = future_to_pass[future]
                result = future.result()
                if result:
                    all_pass_results.append(result)
                    print(all_pass_results)
                    print(f"    Completed ranking pass {pass_num}")
        
        if not all_pass_results:
            print(f"    All ranking passes failed, using random shuffle")
            random.shuffle(group)
            return group
        
        print(f"    Successfully completed {len(all_pass_results)} ranking passes")
        
        # Average the scores across all successful passes
        averaged_scores = {}
        for doc in group:
            case_id = doc.tournament_id
            
            # Collect scores from all passes for this case
            case_scores = {
                'ranks': [],
                'overall_scores': [],
                'argumentation_strength': [],
                'evidence_quality': [],
                'strategic_coherence': [],
                'innovation_uniqueness': [],
                'competitive_viability': [],
                'all_pass_details': []
            }
            
            for pass_result in all_pass_results:
                if case_id in pass_result['scores']:
                    scores = pass_result['scores'][case_id]
                    case_scores['ranks'].append(scores['rank'])
                    case_scores['overall_scores'].append(scores['overall_score'])
                    case_scores['argumentation_strength'].append(scores['argumentation_strength'])
                    case_scores['evidence_quality'].append(scores['evidence_quality'])
                    case_scores['strategic_coherence'].append(scores['strategic_coherence'])
                    case_scores['innovation_uniqueness'].append(scores['innovation_uniqueness'])
                    case_scores['competitive_viability'].append(scores['competitive_viability'])
                    case_scores['all_pass_details'].append(scores)
            
            # Calculate averages and standard deviations
            if case_scores['ranks']:
                averaged_scores[case_id] = {
                    'average_rank': mean(case_scores['ranks']),
                    'rank_stdev': stdev(case_scores['ranks']) if len(case_scores['ranks']) > 1 else 0,
                    'average_overall_score': mean(case_scores['overall_scores']),
                    'average_argumentation_strength': mean(case_scores['argumentation_strength']),
                    'average_evidence_quality': mean(case_scores['evidence_quality']),
                    'average_strategic_coherence': mean(case_scores['strategic_coherence']),
                    'average_innovation_uniqueness': mean(case_scores['innovation_uniqueness']),
                    'average_competitive_viability': mean(case_scores['competitive_viability']),
                    'num_passes': len(case_scores['ranks']),
                    'round_number': round_number,
                    'individual_pass_details': case_scores['all_pass_details']
                }
        
        # Sort group by average overall score (higher is better)
        group.sort(key=lambda doc: averaged_scores.get(doc.tournament_id, {}).get('average_overall_score', 0), reverse=True)
        
        # Attach averaged scores to documents
        for doc in group:
            if doc.tournament_id in averaged_scores:
                # Initialize ranking history if it doesn't exist
                if doc.ranking_history is None:
                    doc.ranking_history = []
                doc.ranking_history.append(averaged_scores[doc.tournament_id])
                
                # Also store the final averaged rank for this round
                doc.current_rank = averaged_scores[doc.tournament_id]['average_rank']
        
        # Display average scores for validation
        print(f"\n    === Average Overall Scores (from {len(all_pass_results)} passes) ===")
        for doc in group:
            if doc.tournament_id in averaged_scores:
                avg_score = averaged_scores[doc.tournament_id]['average_overall_score']
                std_dev = averaged_scores[doc.tournament_id].get('rank_stdev', 0)
                
                # Calculate evidence validation rate
                evidence_val_rate = 0.0
                if doc.evidence_validation:
                    validated = sum(1 for ev in doc.evidence_validation if ev.found)
                    total = len(doc.evidence_validation)
                    evidence_val_rate = validated / total if total > 0 else 0.0
                
                print(f"    {doc.tournament_id}: Score={avg_score:.1f} (std={std_dev:.2f}) | Evidence Val={evidence_val_rate:.2f} | {doc.filename}")
        
        print(f"    Ranking complete. Top case: {group[0].tournament_id if group else 'None'}")
        
        return group
    
    def run_tournament_round(self, docs: List[ProcessedDocument], round_number: int,
                        advancement_rate: float = 0.5, is_final: bool = False) -> List[ProcessedDocument]:
        """Run a single tournament round with tie-breaking and double elimination"""
        print(f"\n=== {'FINAL' if is_final else 'TOURNAMENT'} ROUND {round_number} ===")
        print(f"Starting with {len(docs)} cases")

        # Special handling for final rounds with only 2-3 cases
        if is_final or len(docs) <= 3:
            print(f"  Final ranking of {len(docs)} cases")
            ranked_final = self.rank_group(docs, round_number)

            # In final round, check for very close scores (statistical tie)
            if len(ranked_final) >= 2:
                scores = []
                for doc in ranked_final:
                    if doc.ranking_history and len(doc.ranking_history) > 0:
                        scores.append(doc.ranking_history[-1].get('average_overall_score', 0))
                    else:
                        scores.append(0)

                # Check if top 2 are within tie threshold
                if abs(scores[0] - scores[1]) <= self.tie_threshold:
                    print(f"    STATISTICAL TIE: {ranked_final[0].tournament_id} ({scores[0]:.1f}) ≈ {ranked_final[1].tournament_id} ({scores[1]:.1f})")
                    print(f"    → Using evidence validation as tiebreaker")

                    # Use evidence validation rate as tiebreaker
                    for doc in ranked_final[:2]:
                        if doc.evidence_validation:
                            validated = sum(1 for ev in doc.evidence_validation if ev.found)
                            total = len(doc.evidence_validation)
                            doc.evidence_val_rate = validated / total if total > 0 else 0.0
                        else:
                            doc.evidence_val_rate = 0.0

                    # Re-sort by evidence validation if scores are tied
                    if ranked_final[0].evidence_val_rate < ranked_final[1].evidence_val_rate:
                        ranked_final[0], ranked_final[1] = ranked_final[1], ranked_final[0]
                        print(f"    → Evidence validation: {ranked_final[0].tournament_id} ({ranked_final[0].evidence_val_rate:.2f}) beats {ranked_final[1].tournament_id} ({ranked_final[1].evidence_val_rate:.2f})")

            return ranked_final

        # Regular tournament round logic
        # Create groups for this round
        groups = self.create_tournament_groups(docs)
        print(f"Created {len(groups)} groups")

        # Track advancing and losers bracket
        advancing_docs = []
        losers_bracket = []

        for i, group in enumerate(groups):
            print(f"Group {i+1}/{len(groups)}:")
            ranked_group = self.rank_group(group, round_number)

            # Get scores for tie detection
            scores = {}
            for doc in ranked_group:
                if doc.ranking_history and len(doc.ranking_history) > 0:
                    scores[doc.tournament_id] = doc.ranking_history[-1].get('average_overall_score', 0)
                else:
                    scores[doc.tournament_id] = 0

            # Calculate how many advance from this group
            advance_count = max(1, int(len(ranked_group) * advancement_rate))

            # Check for ties at the cutoff point
            if len(ranked_group) > advance_count:
                cutoff_score = scores[ranked_group[advance_count - 1].tournament_id]
                next_score = scores[ranked_group[advance_count].tournament_id]

                # If scores are within tie threshold
                if abs(cutoff_score - next_score) <= self.tie_threshold:
                    print(f"    TIE DETECTED: {ranked_group[advance_count - 1].tournament_id} ({cutoff_score:.1f}) vs {ranked_group[advance_count].tournament_id} ({next_score:.1f})")

                    # Check if we've already tried to resolve this tie
                    tie_key = tuple(sorted([ranked_group[advance_count - 1].tournament_id, ranked_group[advance_count].tournament_id]))
                    if tie_key not in self.tie_attempts:
                        self.tie_attempts[tie_key] = 1
                        print(f"    → Returning both to pool for re-ranking")
                        # Add both to advancing to re-rank them
                        advancing_from_group = ranked_group[:advance_count + 1]
                    else:
                        # Use evidence validation as secondary tiebreaker
                        print(f"    → Tie already attempted, using evidence validation as tiebreaker")
                        for doc in ranked_group[advance_count-1:advance_count+1]:
                            if doc.evidence_validation:
                                validated = sum(1 for ev in doc.evidence_validation if ev.found)
                                total = len(doc.evidence_validation)
                                doc.evidence_val_rate = validated / total if total > 0 else 0.0
                            else:
                                doc.evidence_val_rate = 0.0

                        # Sort tied cases by evidence validation
                        tied_cases = ranked_group[advance_count-1:advance_count+1]
                        tied_cases.sort(key=lambda d: d.evidence_val_rate, reverse=True)

                        # Replace in ranked group
                        ranked_group[advance_count-1:advance_count+1] = tied_cases
                        advancing_from_group = ranked_group[:advance_count]
                        print(f"    → Evidence validation: {tied_cases[0].tournament_id} ({tied_cases[0].evidence_val_rate:.2f}) beats {tied_cases[1].tournament_id} ({tied_cases[1].evidence_val_rate:.2f})")
                else:
                    advancing_from_group = ranked_group[:advance_count]
            else:
                advancing_from_group = ranked_group[:advance_count]

            # Double elimination tracking
            for j, doc in enumerate(ranked_group):
                if doc not in advancing_from_group:
                    # Track eliminations
                    if doc.tournament_id not in self.elimination_count:
                        self.elimination_count[doc.tournament_id] = 0
                    self.elimination_count[doc.tournament_id] += 1

                    # Double elimination: first loss goes to losers bracket
                    if self.elimination_count[doc.tournament_id] == 1:
                        losers_bracket.append(doc)
                        print(f"      → {doc.tournament_id} to losers bracket (first loss)")
                    else:
                        doc.elimination_round = round_number
                        print(f"      ✗ {doc.tournament_id} eliminated (second loss)")

            advancing_docs.extend(advancing_from_group)

            # Print group results
            print(f"    Advanced: {len(advancing_from_group)}/{len(ranked_group)}")
            for doc in advancing_from_group:
                print(f"      ✓ {doc.tournament_id} ({doc.filename})")

        # Add losers bracket back if we have room
        if losers_bracket and len(advancing_docs) < 8:  # Keep reasonable tournament size
            print(f"\n  Adding {len(losers_bracket)} cases from losers bracket")
            advancing_docs.extend(losers_bracket)

        print(f"Round {round_number} complete: {len(advancing_docs)} cases continue")
        return advancing_docs
    
    def run_full_tournament(self, docs: List[ProcessedDocument]) -> List[ProcessedDocument]:
        """Run complete tournament until we have top 4"""
        print(f"\n🏆 STARTING TOURNAMENT WITH {len(docs)} CASES")
        
        # Assign anonymous IDs
        self.create_anonymous_ids(docs)
        
        current_docs = [doc for doc in docs if doc.classification is not None and doc.error_message is None]
        round_number = 1
        
        # Keep running rounds until we have 4 or fewer cases
        while len(current_docs) > self.group_size:
            current_docs = self.run_tournament_round(current_docs, round_number)
            round_number += 1
            
            # Safety break
            if round_number > 10:
                print("Tournament safety limit reached")
                break
        
        # Final ranking of top cases
        if len(current_docs) > 1:
            # Use is_final flag to handle ties properly in final round
            final_ranked = self.run_tournament_round(current_docs, round_number, advancement_rate=1.0, is_final=True)

            # Assign final rankings
            for i, doc in enumerate(final_ranked):
                doc.final_rank = i + 1

            return final_ranked
        
        return current_docs

class Policy1ACBatchProcessor:
    """Main processor orchestrating the complete pipeline"""
    
    def __init__(self, workstation: Any, validate_evidence: bool = True, group_size: int = 2):
        self.classifier = Policy1ACClassifierTool()
        self.evidence_validator = EvidenceValidator() if validate_evidence else None
        self.tournament_ranker = TournamentRanker(workstation=workstation, group_size=group_size)
        self.validate_evidence = validate_evidence
        self.group_size = group_size
        self.workstation = workstation
        
    async def process_documents(self, folder_path: str) -> List[ProcessedDocument]:
        """Step 1: Extract and classify all documents"""
        print(f"📁 STEP 1: PROCESSING DOCUMENTS FROM {folder_path}")
        
        # Extract text from DOCX files
        documents = DocumentProcessor.process_folder(folder_path)
        print(f"Found {len(documents)} documents")
        
        # Classify each document
        for i, doc in enumerate(documents, 1):
            if doc.error_message:
                continue
                
            print(f"Processing {i}/{len(documents)}: {doc.filename}")
            start_time = datetime.now()
            
            try:
                # Run classification
                result = self.classifier.forward(doc.content)
                doc.classification = result.classification
                
                # Step 2: Validate evidence if requested
                if self.validate_evidence and hasattr(result, 'evidence_validation') and result.evidence_validation:
                    print("  Validating evidence...")
                    evidence_list = [
                        EvidenceValidation(url=ev.url, sentence=ev.sentence) 
                        for ev in result.evidence_validation
                    ]
                    doc.evidence_validation = await self.evidence_validator.validate_evidence_list(evidence_list)
                
                processing_time = (datetime.now() - start_time).total_seconds()
                doc.processing_time = processing_time
                
                print(f"  ✓ {doc.classification.strategic_approach} | {doc.classification.primary_value_framework}")
                
            except Exception as e:
                doc.error_message = f"Processing error: {str(e)}"
                print(f"  ✗ Error: {str(e)}")
        
        return documents
    
    def run_tournament(self, processed_docs: List[ProcessedDocument]) -> List[ProcessedDocument]:
        """Step 3: Run tournament-style ranking"""
        print(f"\n🎯 STEP 3: TOURNAMENT RANKING")
        return self.tournament_ranker.run_full_tournament(processed_docs)
    
    def generate_final_report(self, all_docs: List[ProcessedDocument], 
                            final_rankings: List[ProcessedDocument]) -> str:
        """Generate comprehensive final report with detailed scoring"""
        successful_docs = [d for d in all_docs if d.classification is not None]
        
        report = f"""
🏆 POLICY 1AC TOURNAMENT ANALYSIS REPORT
========================================
Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

PROCESSING SUMMARY:
- Total Documents: {len(all_docs)}
- Successfully Processed: {len(successful_docs)}
- Tournament Participants: {len([d for d in successful_docs if d.tournament_id])}
- Success Rate: {len(successful_docs)/len(all_docs)*100:.1f}%

FINAL TOURNAMENT RANKINGS WITH SCORES:
"""
        
        for doc in final_rankings:
            rank = doc.final_rank or "Unranked"
            report += f"\n{rank}. {doc.filename} (ID: {doc.tournament_id})\n"
            report += f"   Strategic Approach: {doc.classification.strategic_approach}\n"
            report += f"   Value Framework: {doc.classification.primary_value_framework}\n"
            
            # Add latest/final scores if available
            if hasattr(doc, 'ranking_history') and doc.ranking_history:
                latest_scores = doc.ranking_history[-1]  # Most recent ranking
                
                # Handle average scores from multiple passes
                overall = latest_scores.get('average_overall_score', latest_scores.get('overall_score', 'N/A'))
                arg_str = latest_scores.get('average_argumentation_strength', latest_scores.get('argumentation_strength', 'N/A'))
                ev_qual = latest_scores.get('average_evidence_quality', latest_scores.get('evidence_quality', 'N/A'))
                strat_coh = latest_scores.get('average_strategic_coherence', latest_scores.get('strategic_coherence', 'N/A'))
                innov = latest_scores.get('average_innovation_uniqueness', latest_scores.get('innovation_uniqueness', 'N/A'))
                comp_via = latest_scores.get('average_competitive_viability', latest_scores.get('competitive_viability', 'N/A'))
                
                # Format scores only if they're numeric
                report += f"   Overall Score: {f'{overall:.1f}' if isinstance(overall, (int, float)) else overall}/100\n"
                report += f"   Component Scores:\n"
                report += f"     • Argumentation: {f'{arg_str:.1f}' if isinstance(arg_str, (int, float)) else arg_str}/100\n"
                report += f"     • Evidence Quality: {f'{ev_qual:.1f}' if isinstance(ev_qual, (int, float)) else ev_qual}/100\n"
                report += f"     • Strategic Coherence: {f'{strat_coh:.1f}' if isinstance(strat_coh, (int, float)) else strat_coh}/100\n"
                report += f"     • Innovation: {f'{innov:.1f}' if isinstance(innov, (int, float)) else innov}/100\n"
                report += f"     • Competitive Viability: {f'{comp_via:.1f}' if isinstance(comp_via, (int, float)) else comp_via}/100\n"
                
                if latest_scores.get('detailed_reasoning'):
                    reasoning = latest_scores['detailed_reasoning'][:200] + "..." if len(latest_scores['detailed_reasoning']) > 200 else latest_scores['detailed_reasoning']
                    report += f"   Final Reasoning: {reasoning}\n"
            
            # Evidence validation (separate from ranking)
            if doc.evidence_validation:
                validated = sum(1 for ev in doc.evidence_validation if ev.found)
                total = len(doc.evidence_validation)
                report += f"   Evidence Validation (Independent): {validated}/{total} ({validated/total*100:.1f}%)\n"
            
        # Strategic approach distribution
        approach_counts = {}
        for doc in successful_docs:
            approach = doc.classification.strategic_approach
            approach_counts[approach] = approach_counts.get(approach, 0) + 1
        
        report += "\nSTRATEGIC APPROACH DISTRIBUTION:\n"
        for approach, count in sorted(approach_counts.items()):
            report += f"- {approach}: {count} cases ({count/len(successful_docs)*100:.1f}%)\n"
        
        # Evidence validation summary (kept separate from ranking analysis)
        if self.validate_evidence:
            docs_with_evidence = [d for d in successful_docs if d.evidence_validation]
            if docs_with_evidence:
                total_evidence = sum(len(d.evidence_validation) for d in docs_with_evidence)
                validated_evidence = sum(
                    sum(1 for ev in d.evidence_validation if ev.found) 
                    for d in docs_with_evidence
                )
                
                report += f"\nEVIDENCE FIDELITY ANALYSIS (INDEPENDENT OF RANKING):\n"
                report += f"- Documents with Evidence: {len(docs_with_evidence)}\n"
                report += f"- Total Evidence Checked: {total_evidence}\n"
                report += f"- Successfully Validated: {validated_evidence}\n"
                report += f"- Overall Validation Rate: {validated_evidence/total_evidence*100:.1f}%\n"
                
                # Show validation rates for top cases
                report += f"\nEVIDENCE FIDELITY BY RANKING:\n"
                for doc in final_rankings[:4]:  # Top 4
                    if doc.evidence_validation:
                        validated = sum(1 for ev in doc.evidence_validation if ev.found)
                        total = len(doc.evidence_validation)
                        rate = validated/total*100 if total > 0 else 0
                        report += f"- Rank {doc.final_rank} ({doc.filename}): {rate:.1f}% ({validated}/{total})\n"
        
        return report
    
    def save_results(self, all_docs: List[ProcessedDocument], 
                    final_rankings: List[ProcessedDocument],
                    output_file: str = "tournament_results.json"):
        """Save all results to JSON file"""
        results = {
            "analysis_timestamp": datetime.now().isoformat(),
            "tournament_settings": {
                "group_size": self.tournament_ranker.group_size,
                "evidence_validation_enabled": self.validate_evidence
            },
            "processing_summary": {
                "total_documents": len(all_docs),
                "successfully_processed": len([d for d in all_docs if d.classification]),
                "tournament_participants": len([d for d in all_docs if d.tournament_id])
            },
            "final_rankings": [],
            "all_documents": []
        }
        
        # Add final rankings with detailed scores
        for doc in final_rankings:
            rank_data = {
                "rank": doc.final_rank,
                "filename": doc.filename,
                "tournament_id": doc.tournament_id,
                "strategic_approach": doc.classification.strategic_approach,
                "value_framework": doc.classification.primary_value_framework,
                "evidence_validation_rate": None,
                "final_scores": None
            }
            
            # Add evidence validation rate
            if doc.evidence_validation:
                validated = sum(1 for ev in doc.evidence_validation if ev.found)
                total = len(doc.evidence_validation)
                rank_data["evidence_validation_rate"] = validated / total if total > 0 else 0
            
            # Add final ranking scores
            if hasattr(doc, 'ranking_history') and doc.ranking_history:
                rank_data["final_scores"] = doc.ranking_history[-1]
            
            results["final_rankings"].append(rank_data)
        
        # Add all document data
        for doc in all_docs:
            doc_data = {
                "filename": doc.filename,
                "tournament_id": doc.tournament_id,
                "final_rank": doc.final_rank,
                "elimination_round": doc.elimination_round,
                "processing_time": doc.processing_time,
                "error_message": doc.error_message,
                "classification": doc.classification.dict() if doc.classification else None,
                "ranking_history": getattr(doc, 'ranking_history', None)
            }
            results["all_documents"].append(doc_data)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"📊 Results saved to: {output_file}")

# =============================================================================
# MAIN EXECUTION FUNCTION
# =============================================================================

async def run_policy1ac_tournament(workstation: Any, 
                                folder_path: str, 
                                validate_evidence: bool = True,
                                group_size: int = 2,
                                output_file: str = "tournament_results.json"):
    """
    Complete pipeline: Extract -> Classify -> Validate -> Tournament Rank
    
    Args:
        folder_path: Path to folder containing DOCX files
        validate_evidence: Whether to validate evidence citations
        group_size: Size of groups in tournament rounds
        output_file: Where to save results
    """
    
    processor = Policy1ACBatchProcessor(
        workstation=workstation,
        validate_evidence=validate_evidence,
        group_size=group_size
    )
    
    try:
        # Step 1 & 2: Process and classify documents
        all_docs = await processor.process_documents(folder_path)
        
        # Step 3: Run tournament
        final_rankings = processor.run_tournament(all_docs)
        
        # Generate and save results
        report = processor.generate_final_report(all_docs, final_rankings)
        print(report)
        
        processor.save_results(all_docs, final_rankings, output_file)
        
        print(f"\n🎉 Tournament complete! Top 4 cases identified.")
        
        return final_rankings
        
    except Exception as e:
        print(f"❌ Error during processing: {str(e)}")
        raise

# Example usage
if __name__ == "__main__":
    policy_1ac_docs_path = "/home/dgonier/services/agent/data/tournament_folder"
    
    # Run the tournament
    asyncio.run(run_policy1ac_tournament(
        folder_path=policy_1ac_docs_path,
        validate_evidence=True,
        group_size=2,
        output_file="policy1ac_tournament_results.json"
    ))