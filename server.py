# server.py
import argparse
import json
import os
import zipfile
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

from fastmcp import FastMCP

# Global variable to store the data directory path
DATA_DIR = None

mcp = FastMCP("LLM Exports MCP 🤖")

def get_conversation_title(conversation: Dict[str, Any]) -> str:
    """Get conversation title, handling both 'title' and 'name' formats"""
    return conversation.get('title') or conversation.get('name', 'Untitled')

def get_conversation_id(conversation: Dict[str, Any]) -> str:
    """Get conversation ID, handling both 'id' and 'uuid' formats"""
    return conversation.get('id') or conversation.get('uuid', 'No ID')

def find_conversation(conversations: list, identifier: str) -> Dict[str, Any]:
    """Find conversation by ID/UUID or by title/name"""
    # First try to find by ID/UUID
    for conv in conversations:
        conv_id = get_conversation_id(conv)
        if conv_id == identifier:
            return conv
    
    # Then try to find by title/name (case-insensitive)
    identifier_lower = identifier.lower()
    for conv in conversations:
        title = get_conversation_title(conv)
        if title.lower() == identifier_lower:
            return conv
    
    return None

def extract_conversations_from_zips(directory_path: str) -> Dict[str, Any]:
    """Extract conversations.json from all zip files in the directory"""
    conversations_data = {}
    directory = Path(directory_path)
    
    if not directory.exists():
        raise ValueError(f"Directory {directory_path} does not exist")
    
    for zip_file in directory.glob("*.zip"):
        try:
            with zipfile.ZipFile(zip_file, 'r') as zf:
                if 'conversations.json' in zf.namelist():
                    with zf.open('conversations.json') as f:
                        conversations = json.load(f)
                        conversations_data[zip_file.name] = conversations
        except Exception as e:
            print(f"Error processing {zip_file}: {e}")
    
    return conversations_data

@mcp.tool
def convert_conversation_to_markdown(zip_filename: str, identifier: str) -> str:
    """Convert a single conversation from conversations.json to markdown format
    
    Args:
        zip_filename: Name of the zip file containing the conversation
        identifier: ID/UUID or title/name of the conversation to convert
    """
    if not DATA_DIR:
        return "Error: No data directory specified"
    
    conversations_data = extract_conversations_from_zips(DATA_DIR)
    
    if zip_filename not in conversations_data:
        return f"Error: Zip file {zip_filename} not found or doesn't contain conversations.json"
    
    conversations = conversations_data[zip_filename]
    
    # Find the conversation by ID/UUID or title/name
    conversation = find_conversation(conversations, identifier)
    
    if not conversation:
        return f"Error: Conversation with identifier '{identifier}' not found"
    
    # Convert to markdown
    markdown_lines = []
    markdown_lines.append(f"# Conversation: {get_conversation_title(conversation)}")
    markdown_lines.append(f"**ID:** {get_conversation_id(conversation)}")
    
    if 'create_time' in conversation:
        timestamp = datetime.fromtimestamp(conversation['create_time'])
        markdown_lines.append(f"**Created:** {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
    
    markdown_lines.append("")
    
    # Process messages
    mapping = conversation.get('mapping', {})
    
    def process_node(node_id, indent_level=0):
        if node_id not in mapping:
            return
        
        node = mapping[node_id]
        message = node.get('message')
        
        if message and message.get('content'):
            content = message['content']
            author_role = message.get('author', {}).get('role', 'unknown')
            
            if content.get('content_type') == 'text' and content.get('parts'):
                indent = "  " * indent_level
                markdown_lines.append(f"{indent}## {author_role.title()}")
                for part in content['parts']:
                    if part:
                        markdown_lines.append(f"{indent}{part}")
                markdown_lines.append("")
        
        # Process children
        for child_id in node.get('children', []):
            process_node(child_id, indent_level)
    
    # Find root nodes (nodes with no parent)
    root_nodes = [node_id for node_id, node in mapping.items() 
                  if node.get('parent') is None]
    
    for root_id in root_nodes:
        process_node(root_id)
    
    return "\n".join(markdown_lines)

@mcp.tool
def summarize_conversation(zip_filename: str, identifier: str) -> str:
    """Summarize a complete conversation from conversations.json
    
    Args:
        zip_filename: Name of the zip file containing the conversation
        identifier: ID/UUID or title/name of the conversation to summarize
    """
    if not DATA_DIR:
        return "Error: No data directory specified"
    
    conversations_data = extract_conversations_from_zips(DATA_DIR)
    
    if zip_filename not in conversations_data:
        return f"Error: Zip file {zip_filename} not found or doesn't contain conversations.json"
    
    conversations = conversations_data[zip_filename]
    
    # Find the conversation by ID/UUID or title/name
    conversation = find_conversation(conversations, identifier)
    
    if not conversation:
        return f"Error: Conversation with identifier '{identifier}' not found"
    
    # Generate summary
    title = get_conversation_title(conversation)
    message_count = len(conversation.get('mapping', {}))
    
    if 'create_time' in conversation:
        timestamp = datetime.fromtimestamp(conversation['create_time'])
        created = timestamp.strftime('%Y-%m-%d %H:%M:%S')
    else:
        created = "Unknown"
    
    # Count messages by role
    mapping = conversation.get('mapping', {})
    role_counts = {}
    
    for node in mapping.values():
        message = node.get('message')
        if message and message.get('content'):
            role = message.get('author', {}).get('role', 'unknown')
            role_counts[role] = role_counts.get(role, 0) + 1
    
    summary_lines = [
        f"**Conversation Summary**",
        f"Title: {title}",
        f"ID: {get_conversation_id(conversation)}",
        f"Created: {created}",
        f"Total nodes: {message_count}",
        f"Message distribution: {dict(role_counts)}"
    ]
    
    return "\n".join(summary_lines)

@mcp.tool
def search_conversations(query: str) -> str:
    """Search for conversations that contain a specific topic or keyword
    
    Args:
        query: The keyword or phrase to search for in conversation titles and content
    """
    if not DATA_DIR:
        return "Error: No data directory specified"
    
    conversations_data = extract_conversations_from_zips(DATA_DIR)
    
    if not conversations_data:
        return "No zip files with conversations.json found in the data directory"
    
    matching_conversations = []
    keyword_lower = query.lower()
    
    for zip_name, conversations in conversations_data.items():
        for conv in conversations:
            title = get_conversation_title(conv)
            conv_id = get_conversation_id(conv)
            
            # Check if keyword is in title
            title_match = keyword_lower in title.lower()
            
            # Check if keyword is in conversation content
            content_match = False
            mapping = conv.get('mapping', {})
            
            for node in mapping.values():
                message = node.get('message')
                if message and message.get('content'):
                    content = message['content']
                    if content.get('content_type') == 'text' and content.get('parts'):
                        for part in content['parts']:
                            if part and keyword_lower in str(part).lower():
                                content_match = True
                                break
                if content_match:
                    break
            
            if title_match or content_match:
                if 'create_time' in conv:
                    timestamp = datetime.fromtimestamp(conv['create_time'])
                    created = timestamp.strftime('%Y-%m-%d')
                else:
                    created = "Unknown date"
                
                match_type = []
                if title_match:
                    match_type.append("title")
                if content_match:
                    match_type.append("content")
                
                matching_conversations.append({
                    'zip': zip_name,
                    'title': title,
                    'id': conv_id,
                    'created': created,
                    'match_type': match_type
                })
    
    if not matching_conversations:
        return f"No conversations found containing '{query}'"
    
    result_lines = [f"**Search Results for '{query}':**"]
    
    current_zip = None
    for match in matching_conversations:
        if match['zip'] != current_zip:
            result_lines.append(f"\n**From {match['zip']}:**")
            current_zip = match['zip']
        
        match_info = f" (matched in: {', '.join(match['match_type'])})"
        result_lines.append(f"- {match['title']} (ID: {match['id']}, Created: {match['created']}){match_info}")
    
    return "\n".join(result_lines)

@mcp.tool
def search_and_summarize_conversations(query: str, max_results: int = 5) -> str:
    """Search for conversations and provide summaries of matching results
    
    Args:
        query: The keyword or phrase to search for in conversation titles and content
        max_results: Maximum number of conversations to summarize (default: 5)
    """
    if not DATA_DIR:
        return "Error: No data directory specified"
    
    conversations_data = extract_conversations_from_zips(DATA_DIR)
    
    if not conversations_data:
        return "No zip files with conversations.json found in the data directory"
    
    matching_conversations = []
    keyword_lower = query.lower()
    
    # Search for matching conversations (reuse search logic)
    for zip_name, conversations in conversations_data.items():
        for conv in conversations:
            title = get_conversation_title(conv)
            conv_id = get_conversation_id(conv)
            
            # Check if keyword is in title
            title_match = keyword_lower in title.lower()
            
            # Check if keyword is in conversation content
            content_match = False
            mapping = conv.get('mapping', {})
            
            for node in mapping.values():
                message = node.get('message')
                if message and message.get('content'):
                    content = message['content']
                    if content.get('content_type') == 'text' and content.get('parts'):
                        for part in content['parts']:
                            if part and keyword_lower in str(part).lower():
                                content_match = True
                                break
                if content_match:
                    break
            
            if title_match or content_match:
                if 'create_time' in conv:
                    timestamp = datetime.fromtimestamp(conv['create_time'])
                    created = timestamp.strftime('%Y-%m-%d')
                else:
                    created = "Unknown date"
                
                match_type = []
                if title_match:
                    match_type.append("title")
                if content_match:
                    match_type.append("content")
                
                matching_conversations.append({
                    'zip': zip_name,
                    'conversation': conv,
                    'title': title,
                    'id': conv_id,
                    'created': created,
                    'match_type': match_type
                })
    
    if not matching_conversations:
        return f"No conversations found containing '{query}'"
    
    # Limit results
    matching_conversations = matching_conversations[:max_results]
    
    result_lines = [f"**Search and Summary Results for '{query}'**"]
    result_lines.append(f"Found {len(matching_conversations)} matching conversation(s):")
    result_lines.append("")
    
    # Generate summary for each matching conversation
    for i, match in enumerate(matching_conversations, 1):
        conv = match['conversation']
        
        result_lines.append(f"## {i}. {match['title']}")
        result_lines.append(f"**Source:** {match['zip']}")
        result_lines.append(f"**ID:** {match['id']}")
        result_lines.append(f"**Created:** {match['created']}")
        result_lines.append(f"**Matched in:** {', '.join(match['match_type'])}")
        
        # Generate summary stats
        message_count = len(conv.get('mapping', {}))
        
        # Count messages by role
        mapping = conv.get('mapping', {})
        role_counts = {}
        
        for node in mapping.values():
            message = node.get('message')
            if message and message.get('content'):
                role = message.get('author', {}).get('role', 'unknown')
                role_counts[role] = role_counts.get(role, 0) + 1
        
        result_lines.append(f"**Total nodes:** {message_count}")
        result_lines.append(f"**Message distribution:** {dict(role_counts)}")
        
        # Extract a snippet of content that contains the query
        snippet = ""
        for node in mapping.values():
            message = node.get('message')
            if message and message.get('content'):
                content = message['content']
                if content.get('content_type') == 'text' and content.get('parts'):
                    for part in content['parts']:
                        if part and keyword_lower in str(part).lower():
                            # Extract snippet around the keyword
                            part_str = str(part)
                            part_lower = part_str.lower()
                            keyword_pos = part_lower.find(keyword_lower)
                            
                            # Get context around the keyword
                            start = max(0, keyword_pos - 100)
                            end = min(len(part_str), keyword_pos + len(query) + 100)
                            snippet = "..." + part_str[start:end] + "..."
                            
                            if start == 0:
                                snippet = snippet[3:]  # Remove leading "..."
                            if end == len(part_str):
                                snippet = snippet[:-3]  # Remove trailing "..."
                            
                            break
            if snippet:
                break
        
        if snippet:
            result_lines.append(f"**Snippet:** {snippet}")
        
        result_lines.append("")
    
    return "\n".join(result_lines)

@mcp.tool
def debug_zip_processing() -> str:
    """Debug information about zip file processing"""
    if not DATA_DIR:
        return "Error: No data directory specified"
    
    directory = Path(DATA_DIR)
    if not directory.exists():
        return f"Error: Directory {DATA_DIR} does not exist"
    
    zip_files = list(directory.glob("*.zip"))
    result_lines = [f"**Debug: Processing directory {DATA_DIR}**"]
    result_lines.append(f"Found {len(zip_files)} zip files:")
    
    for zip_file in zip_files:
        result_lines.append(f"- {zip_file.name}")
        try:
            with zipfile.ZipFile(zip_file, 'r') as zf:
                files_in_zip = zf.namelist()
                has_conversations = 'conversations.json' in files_in_zip
                result_lines.append(f"  - Contains conversations.json: {has_conversations}")
                if has_conversations:
                    with zf.open('conversations.json') as f:
                        conversations = json.load(f)
                        result_lines.append(f"  - Number of conversations: {len(conversations)}")
                result_lines.append(f"  - All files in zip: {files_in_zip}")
        except Exception as e:
            result_lines.append(f"  - Error processing: {e}")
        result_lines.append("")
    
    return "\n".join(result_lines)

@mcp.tool
def list_available_conversations() -> str:
    """List all available conversations from all zip files in the data directory"""
    if not DATA_DIR:
        return "Error: No data directory specified"
    
    conversations_data = extract_conversations_from_zips(DATA_DIR)
    
    if not conversations_data:
        return "No zip files with conversations.json found in the data directory"
    
    result_lines = ["**Available Conversations:**"]
    
    for zip_name, conversations in conversations_data.items():
        result_lines.append(f"\n**From {zip_name}:**")
        
        for conv in conversations:
            title = get_conversation_title(conv)
            conv_id = get_conversation_id(conv)
            if 'create_time' in conv:
                timestamp = datetime.fromtimestamp(conv['create_time'])
                created = timestamp.strftime('%Y-%m-%d')
            else:
                created = "Unknown date"
            
            result_lines.append(f"- {title} (ID: {conv_id}, Created: {created})")
    
    return "\n".join(result_lines)

def main():
    global DATA_DIR
    
    parser = argparse.ArgumentParser(description='LLM Exports MCP Server')
    parser.add_argument('--data-dir', '-d', type=str, default='./data',
                       help='Directory containing zip files with conversations.json (default: ./data)')
    
    args, _ = parser.parse_known_args()
    
    # Expand user path (~) if present
    DATA_DIR = os.path.expanduser(args.data_dir)
    
    print(f"LLM Exports MCP Server starting with data directory: {DATA_DIR}")
    
    # Run the MCP server
    mcp.run()

if __name__ == "__main__":
    main()