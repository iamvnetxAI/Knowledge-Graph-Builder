import ollama
import json
import re
import asyncio
from typing import Dict, List, Any, Tuple
from app.config import settings
from app.schemas import NodeBase, EdgeBase
import logging
import httpx

logger = logging.getLogger(__name__)

class AIService:
    """Handles AI-powered entity and relationship extraction using Ollama"""
    
    def __init__(self):
        self.client = ollama.AsyncClient(host=settings.ollama_host)
        self.model = settings.ai_model
        self.temperature = settings.ai_temperature
        self.timeout = settings.ai_timeout
        self.max_chunk_size = 3000  # Reduced for better Ollama performance
        
    async def extract_knowledge_graph(self, text: str) -> Dict[str, List[Any]]:
        """Extract entities and relationships from text using AI"""
        try:
            # Split text into chunks if too long
            chunks = self._split_text(text)
            
            all_nodes = []
            all_edges = []
            node_id_counter = 1
            
            for i, chunk in enumerate(chunks):
                chunk_result = await self._extract_from_chunk(chunk, node_id_counter)
                
                # Merge results
                chunk_nodes = chunk_result.get('nodes', [])
                chunk_edges = chunk_result.get('edges', [])
                
                all_nodes.extend(chunk_nodes)
                all_edges.extend(chunk_edges)
                
                # Update counter
                if chunk_nodes:
                    node_id_counter = max([int(node['id'][1:]) for node in chunk_nodes if node['id'].startswith('n')]) + 1
            
            # Post-process to remove duplicates and merge similar entities
            processed_nodes, processed_edges = self._post_process_results(all_nodes, all_edges)
            
            return {
                "nodes": processed_nodes,
                "edges": processed_edges
            }
            
        except Exception as e:
            logger.error(f"Error in AI extraction: {str(e)}")
            raise Exception(f"AI extraction failed: {str(e)}")
    
    def _split_text(self, text: str) -> List[str]:
        """Split text into smaller chunks for processing"""
        if len(text) <= self.max_chunk_size:
            return [text]
        
        chunks = []
        sentences = re.split(r'[.!?]+', text)
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= self.max_chunk_size:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    async def _extract_from_chunk(self, text_chunk: str, start_id: int) -> Dict[str, List[Any]]:
        """Extract entities and relationships from a single text chunk using Ollama"""
        try:
            # Simplified prompt optimized for Ollama
            system_prompt = """You are an expert at extracting entities and relationships from text. 
Extract entities (people, organizations, locations, events, concepts) and their relationships.
ALWAYS respond with valid JSON in this exact format:
{
  "nodes": [
    {"id": "n1", "label": "Entity Name", "type": "Person|Organization|Location|Event|Concept", "confidence": 0.95, "source_text": "relevant text"}
  ],
  "edges": [
    {"source": "n1", "target": "n2", "relationship": "works_at", "confidence": 0.90, "source_text": "relevant text"}
  ]
}
Only return the JSON, no other text."""

            user_prompt = f"Extract entities and relationships from this text:\n\n{text_chunk}"
            
            response = await self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={
                    "temperature": self.temperature,
                    "top_p": 0.9,
                    "num_predict": 1000
                }
            )
            
            content = response['message']['content']
            
            # Clean and parse JSON
            content = self._clean_json_response(content)
            result = json.loads(content)
            
            # Validate and fix node IDs
            result = self._fix_node_ids(result, start_id)
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}, Content: {content if 'content' in locals() else 'No content'}")
            return {"nodes": [], "edges": []}
        except Exception as e:
            logger.error(f"Error in chunk extraction: {str(e)}")
            return {"nodes": [], "edges": []}
    
    def _clean_json_response(self, content: str) -> str:
        """Clean AI response to ensure valid JSON"""
        # Remove any text before the first {
        start_idx = content.find('{')
        if start_idx != -1:
            content = content[start_idx:]
        
        # Remove any text after the last }
        end_idx = content.rfind('}')
        if end_idx != -1:
            content = content[:end_idx + 1]
        
        return content
    
    def _fix_node_ids(self, result: Dict, start_id: int) -> Dict:
        """Ensure node IDs are properly formatted and unique"""
        if 'nodes' not in result:
            return result
        
        id_mapping = {}
        
        for i, node in enumerate(result['nodes']):
            old_id = node.get('id', f'n{start_id + i}')
            new_id = f'n{start_id + i}'
            id_mapping[old_id] = new_id
            node['id'] = new_id
        
        # Update edge references
        if 'edges' in result:
            for edge in result['edges']:
                if edge.get('source') in id_mapping:
                    edge['source'] = id_mapping[edge['source']]
                if edge.get('target') in id_mapping:
                    edge['target'] = id_mapping[edge['target']]
        
        return result
    
    def _post_process_results(self, nodes: List[Dict], edges: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """Post-process results to remove duplicates and improve quality"""
        # Remove duplicate nodes based on label similarity
        unique_nodes = []
        node_mapping = {}
        
        for node in nodes:
            label = node.get('label', '').lower().strip()
            node_type = node.get('type', '')
            
            # Check for similar existing node
            similar_node = None
            for existing_node in unique_nodes:
                existing_label = existing_node.get('label', '').lower().strip()
                if (self._are_similar_labels(label, existing_label) and 
                    existing_node.get('type') == node_type):
                    similar_node = existing_node
                    break
            
            if similar_node:
                # Map this node's ID to the existing node's ID
                node_mapping[node['id']] = similar_node['id']
            else:
                unique_nodes.append(node)
                node_mapping[node['id']] = node['id']
        
        # Update edges with new node mappings
        unique_edges = []
        seen_edges = set()
        
        for edge in edges:
            source = node_mapping.get(edge.get('source'))
            target = node_mapping.get(edge.get('target'))
            
            if source and target and source != target:
                edge_key = f"{source}-{edge.get('relationship')}-{target}"
                if edge_key not in seen_edges:
                    edge['source'] = source
                    edge['target'] = target
                    unique_edges.append(edge)
                    seen_edges.add(edge_key)
        
        return unique_nodes, unique_edges
    
    def _are_similar_labels(self, label1: str, label2: str) -> bool:
        """Check if two labels are similar enough to be considered the same entity"""
        if not label1 or not label2:
            return False
        
        # Exact match
        if label1 == label2:
            return True
        
        # Check if one is contained in the other (for cases like "John" vs "John Smith")
        if len(label1) > 3 and len(label2) > 3:
            shorter, longer = (label1, label2) if len(label1) < len(label2) else (label2, label1)
            if shorter in longer:
                return True
        
        # Simple similarity check (can be enhanced with more sophisticated algorithms)
        common_words = set(label1.split()) & set(label2.split())
        if common_words and len(common_words) >= min(len(label1.split()), len(label2.split())) * 0.5:
            return True
        
        return False