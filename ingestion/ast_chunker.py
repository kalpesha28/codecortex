import os
from tree_sitter import Language, Parser
import tree_sitter_python as tspython
import tree_sitter_javascript as tsjavascript
import tree_sitter_typescript as tstypescript

# Initialize the exact compiler grammars for each language
PY_LANGUAGE = Language(tspython.language())
JS_LANGUAGE = Language(tsjavascript.language())
TS_LANGUAGE = Language(tstypescript.language_typescript())
TSX_LANGUAGE = Language(tstypescript.language_tsx())

# Map file extensions to their parser
EXTENSION_MAP = {
    ".py": PY_LANGUAGE,
    ".js": JS_LANGUAGE,
    ".jsx": JS_LANGUAGE, 
    ".ts": TS_LANGUAGE,
    ".tsx": TSX_LANGUAGE,
}

def get_node_name(node, source_bytes):
    """Helper to find the name of a function or class."""
    for child in node.children:
        # Standard function/class name
        if child.type in ['identifier', 'property_identifier', 'name']:
            return source_bytes[child.start_byte:child.end_byte].decode('utf8')
    return "UnknownComponent"

def extract_chunks_from_file(file_path):
    """Parses a file into semantic chunks based on its programming language."""
    _, ext = os.path.splitext(file_path)
    
    # Skip unsupported files (like .json, .md, .txt)
    if ext not in EXTENSION_MAP:
        return []

    # Set up the parser for this specific language
    language = EXTENSION_MAP[ext]
    parser = Parser(language)

    try:
        with open(file_path, "rb") as f:
            source_code = f.read()
    except Exception as e:
        print(f"Could not read {file_path}: {e}")
        return []

    tree = parser.parse(source_code)
    chunks = []

    def traverse(node):
        is_arrow_function = False
        
        # Check if it's a React component or arrow function (e.g., const App = () => {})
        if node.type in ['variable_declarator', 'lexical_declaration']:
            if any(c.type == 'arrow_function' for c in node.children) or \
               any(c.type == 'arrow_function' for child in node.children for c in child.children):
                is_arrow_function = True

        # Target nodes: Functions, Classes, Async Functions, Arrow Functions, Methods
        target_types = [
            'function_definition', 'class_definition', 'async_function_definition', # Python
            'function_declaration', 'class_declaration', 'method_definition' # JS/TS
        ]

        if node.type in target_types or is_arrow_function:
            chunk_name = get_node_name(node, source_code)
            content = source_code[node.start_byte:node.end_byte].decode('utf8', errors='ignore')
            
            chunks.append({
                "chunk_name": chunk_name,
                "chunk_type": "arrow_function" if is_arrow_function else node.type,
                "file_path": file_path,
                "language": ext,
                "start_line": node.start_point[0] + 1,
                "end_line": node.end_point[0] + 1,
                "content": content
            })
            
            # If it's a class, we want to go inside and get the methods too!
            if node.type in ['class_definition', 'class_declaration']:
                for child in node.children:
                    traverse(child)
        else:
            # Keep digging down the tree
            for child in node.children:
                traverse(child)

    traverse(tree.root_node)
    return chunks

if __name__ == "__main__":
    # Test block to verify it works
    print("Tree-sitter module loaded successfully with multi-language support!")