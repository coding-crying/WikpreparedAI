import os
import glob
import threading
from pathlib import Path
from libzim.reader import Archive
from libzim.search import Query, Searcher
from strip_tags import strip_tags
import llama_cpp

class WikiBackend:
    _instance = None
    _lock = threading.Lock()

    def __init__(self):
        # State
        self.zim_path = None
        self.model_path = None
        
        # Core Objects
        self.zim_archive = None
        self.searcher = None
        self.llm = None
        
        # Thread safety
        self.zim_lock = threading.Lock()
        self.llm_lock = threading.Lock()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def initialize_paths(self, zim_path=None, model_path=None):
        """Auto-detects files if paths not provided."""
        if not zim_path:
            # Recursive search for .zim, favoring largest file
            zims = glob.glob("*.zim") + glob.glob("**/*.zim", recursive=True)
            if zims:
                zim_path = max(zims, key=os.path.getsize)
        
        if not model_path:
            models = glob.glob("*.gguf") + glob.glob("**/*.gguf", recursive=True)
            if models:
                model_path = models[0] # Just pick the first one found

        self.zim_path = zim_path
        self.model_path = model_path
        
        return self.zim_path, self.model_path

    def load_resources(self, load_model=True, load_zim=True):
        """Loads heavy resources into memory."""
        status = {}
        
        # Load ZIM
        if load_zim and self.zim_path:
            try:
                with self.zim_lock:
                    if self.zim_archive is None:
                        print(f"Loading ZIM: {self.zim_path}")
                        self.zim_archive = Archive(Path(self.zim_path))
                        self.searcher = Searcher(self.zim_archive)
                status['zim'] = "Loaded"
            except Exception as e:
                print(f"ZIM Load Error: {e}")
                status['zim'] = f"Error: {e}"
        
        # Load LLM
        if load_model and self.model_path:
            try:
                with self.llm_lock:
                    if self.llm is None:
                        print(f"Loading Model: {self.model_path}")
                        # n_ctx should be adjustable closer to 4096 for lower RAM usage on "lightweight" setups
                        self.llm = llama_cpp.Llama(
                            model_path=self.model_path, 
                            n_ctx=4096, 
                            verbose=False,
                            n_gpu_layers=0 # Force CPU for compatibility/portability unless configured otherwise
                        )
                status['model'] = "Loaded"
            except Exception as e:
                print(f"Model Load Error: {e}")
                status['model'] = f"Error: {e}"
                
        return status

    def search_exact(self, query_text, limit=5):
        """Standard keyword search using libzim."""
        if not self.searcher: return []
        
        results = []
        try:
            with self.zim_lock:
                query = Query().set_query(query_text)
                search = self.searcher.search(query)
                # libzim results are C++ objects, converting to simple list
                res_objs = list(search.getResults(0, limit))
                for res in res_objs:
                    results.append(res.getPath())
        except Exception as e:
            print(f"Search Error: {e}")
        return results

    def get_article_content(self, article_path, max_length=6000):
        if not self.zim_archive: return ""
        try:
            with self.zim_lock:
                entry = self.zim_archive.get_entry_by_path(article_path)
                item = entry.get_item()
                content = bytes(item.content).decode("UTF-8")
                # Lightweight stripping
                text = strip_tags(content, minify=True, remove_blank_lines=True)
                return text[:max_length]
        except Exception as e:
            print(f"Read Error: {e}")
            return ""

    def run_llm(self, messages, max_tokens=500, stream=False, callback=None):
        if not self.llm: return "Model not loaded."
        
        with self.llm_lock:
            try:
                output = self.llm.create_chat_completion(
                    messages=messages, 
                    max_tokens=max_tokens, 
                    temperature=0.7, 
                    stream=stream
                )
                
                if stream and callback:
                    full_resp = ""
                    for chunk in output:
                        choices = chunk.get('choices', [])
                        if not choices: continue
                        delta = choices[0].get('delta', {})
                        text = delta.get('content', '')
                        if text:
                            full_resp += text
                            callback(text)
                    return full_resp
                else:
                    return output['choices'][0]['message']['content']
            except Exception as e:
                return f"Inference Error: {e}"
