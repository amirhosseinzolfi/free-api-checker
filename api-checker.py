import streamlit as st
import asyncio
import aiohttp
import json
from collections import defaultdict
from typing import List, Dict, Tuple, Any
import pandas as pd
from datetime import datetime
import ssl
import subprocess
import sys
import time
import requests
import threading
import os
import signal
import atexit
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- G4F Server Management ---

class G4FServerManager:
    def __init__(self):
        self.server_process = None
        self.current_version = None
        self.server_port = int(os.getenv("G4F_SERVER_PORT", 13377))
        
    def is_server_running(self) -> bool:
        """Check if the g4f server is currently running."""
        try:
            response = requests.get(f"http://localhost:{self.server_port}/v1/models", timeout=2)
            return response.status_code == 200
        except (requests.ConnectionError, requests.Timeout):
            return False
    
    def stop_server(self):
        """Stop the current g4f server."""
        if self.server_process:
            try:
                if os.name == 'nt':  # Windows
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(self.server_process.pid)], 
                                   capture_output=True)
                else:  # Unix-like
                    self.server_process.terminate()
                    self.server_process.wait(timeout=10)
            except Exception as e:
                print(f"Error stopping server: {e}")
            finally:
                self.server_process = None
                self.current_version = None
    
    def install_g4f_version(self, version: str) -> Tuple[bool, str]:
        """Install a specific version of g4f."""
        try:
            if version == "latest":
                install_command = ["pip", "install", "--force-reinstall", "g4f[all]"]
            else:
                install_command = ["pip", "install", "--force-reinstall", f"g4f[all]=={version}"]
            
            result = subprocess.run(
                [sys.executable, "-m"] + install_command,
                capture_output=True, text=True, timeout=300
            )
            
            if result.returncode == 0:
                return True, f"Successfully installed g4f version {version}"
            else:
                return False, f"Failed to install g4f version {version}: {result.stderr}"
                
        except subprocess.TimeoutExpired:
            return False, f"Installation of g4f version {version} timed out"
        except Exception as e:
            return False, f"Error installing g4f version {version}: {str(e)}"
    
    def start_server(self, version: str = None) -> Tuple[bool, str]:
        """Start the g4f server with specified version."""
        # Stop any existing server
        self.stop_server()
        
        # Install the requested version if specified
        if version and version != self.current_version:
            success, message = self.install_g4f_version(version)
            if not success:
                return False, message
        
        try:
            # Start the server in a separate process
            self.server_process = subprocess.Popen(
                ["g4f", "api", "--port", str(self.server_port)],
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                text=True,
                creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0
            )
            
            # Wait for server to be ready
            for i in range(30):  # 30 second timeout
                if self.server_process.poll() is not None:
                    stdout, stderr = self.server_process.communicate()
                    return False, f"Server failed to start. Error: {stderr[:200]}"
                
                if self.is_server_running():
                    self.current_version = version
                    return True, f"G4F server started successfully on port {self.server_port}"
                
                time.sleep(1)
            
            # If we get here, server didn't start in time
            self.stop_server()
            return False, "Server failed to start within 30 seconds"
            
        except Exception as e:
            return False, f"Error starting server: {str(e)}"

# Global server manager instance
if 'g4f_server' not in st.session_state:
    st.session_state.g4f_server = G4FServerManager()

# Cleanup function to stop server on app exit
def cleanup_server():
    if 'g4f_server' in st.session_state:
        st.session_state.g4f_server.stop_server()

atexit.register(cleanup_server)

# --- Configuration & API Logic (from check_api.py) ---

# List of provider configurations
PROVIDERS = [
    {"base_url": "https://g4f.dev/api/groq", "name": "Groq"},
    {"base_url": "https://g4f.dev/api/ollama", "name": "Ollama"},
    {"base_url": "https://g4f.dev/api/pollinations.ai", "name": "Pollinations AI"},
    {"base_url": "https://g4f.dev/api/nvidia", "name": "Nvidia"},
    {"base_url": "https://g4f.dev/ai/gemini", "name": "Gemini"},
    {
        "base_url": "https://g4f.dev/v1",
        "name": "G4F V1 (API Key)",
        "api_key": os.getenv("G4F_API_KEY", "")
    },
    {"base_url": "https://g4f.dev/api/Azure", "name": "Azure", "api_key": os.getenv("AZURE_API_KEY", "")},
    {"base_url": "https://g4f.dev/api/gpt-oss-120b", "name": "GPT OSS 120B", "api_key": os.getenv("GPT_OSS_120B_API_KEY", "")},
    {"base_url": "https://localhost:13377/v1", "name": "Local Instance", "verify_ssl": False},
    {"base_url": "http://141.98.210.15:15203/v1", "name": "Remote Instance"},
]

DEFAULT_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json"
}

TEST_PAYLOAD_TEMPLATE = {
    "messages": [{"role": "user", "content": "Say hi"}],
    "temperature": 0.7,
}

REQUEST_TIMEOUT = 20

async def get_models(session: aiohttp.ClientSession, base_url: str, headers: Dict[str, str], verify_ssl: bool = True, api_key: str = None) -> Tuple[str, List[str]]:
    """Fetches the list of available models from a provider's /models endpoint."""
    models_url = f"{base_url}/models"
    print(f"🔍 Discovering models for {base_url}...")
    
    request_headers = headers.copy()
    if api_key:
        request_headers["Authorization"] = f"Bearer {api_key}"
    
    try:
        async with session.get(models_url, headers=request_headers, timeout=REQUEST_TIMEOUT, ssl=verify_ssl) as response:
            if response.status == 200:
                data = await response.json()
                if "data" in data and isinstance(data["data"], list):
                    model_ids = [model.get("id") for model in data["data"] if model.get("id")]
                    if model_ids:
                        print(f"✅ Found {len(model_ids)} models for {base_url}")
                        return "OK", model_ids
                    else:
                        return "Error: 'data' array is empty or contains no model IDs.", []
                else:
                    if isinstance(data, list) and all(isinstance(item, dict) and 'id' in item for item in data):
                         model_ids = [model.get("id") for model in data if model.get("id")]
                         print(f"✅ Found {len(model_ids)} models for {base_url} (flat list)")
                         return "OK", model_ids
                    return "Error: Response JSON format is unexpected.", []
            else:
                return f"Error: HTTP {response.status}", []
    except aiohttp.ClientError as e:
        return f"Error: Network issue ({type(e).__name__})", []
    except asyncio.TimeoutError:
        return "Error: Request timed out", []
    except json.JSONDecodeError:
        return "Error: Failed to decode JSON from response", []

async def test_model_completion(session: aiohttp.ClientSession, base_url: str, model_id: str, headers: Dict[str, str], verify_ssl: bool = True, api_key: str = None) -> Tuple[str, str]:
    """Tests a specific model by sending a chat completion request."""
    completions_url = f"{base_url}/chat/completions"
    payload = {"model": model_id, **TEST_PAYLOAD_TEMPLATE}
    
    if api_key:
        payload["api_key"] = api_key
    
    request_headers = headers.copy()
    if api_key:
        request_headers["Authorization"] = f"Bearer {api_key}"
    
    try:
        async with session.post(completions_url, json=payload, headers=request_headers, timeout=REQUEST_TIMEOUT, ssl=verify_ssl) as response:
            if response.status == 200:
                try:
                    data = await response.json()
                    if "choices" in data and data["choices"] and "message" in data["choices"][0] and "content" in data["choices"][0]["message"]:
                        content = data["choices"][0]["message"]["content"]
                        if content and isinstance(content, str):
                            return "✅ Works", "OK"
                        else:
                            return "❌ Failed", "Empty response content"
                    else:
                        return "❌ Failed", "Invalid response structure"
                except json.JSONDecodeError:
                    return "❌ Failed", "Could not decode JSON"
            else:
                return "❌ Failed", f"HTTP {response.status}"
    except aiohttp.ClientError:
        return "❌ Failed", "Network error"
    except asyncio.TimeoutError:
        return "❌ Failed", "Request timed out"

async def run_tests(selected_providers: List[Dict], progress_callback=None) -> Dict[str, List[Dict]]:
    """
    Run tests on selected providers and return results.
    progress_callback: Optional function to call with progress updates (provider_name, status, message)
    """
    results = defaultdict(list)
    
    async with aiohttp.ClientSession() as session:
        model_discovery_tasks = []
        for provider in selected_providers:
            base_url = provider["base_url"]
            request_headers = {**DEFAULT_HEADERS, **provider.get("headers", {})}
            verify_ssl = provider.get("verify_ssl", True)
            api_key = provider.get("api_key", None)
            model_discovery_tasks.append(get_models(session, base_url, request_headers, verify_ssl, api_key))

        discovered_models_results = await asyncio.gather(*model_discovery_tasks)
        
        provider_models: Dict[str, List[str]] = {}
        for provider, (status, models) in zip(selected_providers, discovered_models_results):
            url = provider["base_url"]
            name = provider.get("name", url)
            
            if progress_callback:
                progress_callback(name, "discovering", f"Found {len(models)} models" if status == "OK" else status)
            
            if status == "OK":
                provider_models[url] = models
            else:
                results[url].append({"model": "N/A", "status": "❌ Failed", "reason": status, "provider_name": name})

        test_tasks = []
        for provider in selected_providers:
            url = provider["base_url"]
            name = provider.get("name", url)
            
            if url in provider_models:
                models = provider_models[url]
                if progress_callback:
                    progress_callback(name, "testing", f"Testing {len(models)} models...")
                    
                request_headers = {**DEFAULT_HEADERS, **provider.get("headers", {})}
                verify_ssl = provider.get("verify_ssl", True)
                api_key = provider.get("api_key", None)
                
                for model_id in models:
                    task = asyncio.create_task(test_model_completion(session, url, model_id, request_headers, verify_ssl, api_key))
                    test_tasks.append((url, name, model_id, task))

        for url, name, model_id, task in test_tasks:
            status, reason = await task
            results[url].append({
                "model": model_id, 
                "status": status, 
                "reason": reason,
                "provider_name": name
            })

    return dict(results)

# --- Version Comparison Logic ---

# Curated list of gpt4free versions to test
G4F_VERSIONS = [
    "0.5.0.1", "0.5.0.2", "0.5.0.3", "0.5.0.4", "0.5.1.0", "0.5.1.1", "0.5.1.2", 
    "0.5.1.3", "0.5.1.4", "0.5.1.5", "0.5.1.6", "0.5.2.0", "0.5.2.1", "0.5.2.2", 
    "0.5.2.3", "0.5.2.4", "0.5.2.5", "0.5.2.6", "0.5.2.7", "0.5.2.8", "0.5.2.9", 
    "0.5.3.0", "0.5.3.1", "0.5.3.2", "0.5.4.0", "0.5.4.1", "0.5.4.2", "0.5.4.3", 
    "0.5.4.4", "0.5.4.5", "0.5.4.6", "0.5.5.0", "0.5.5.1", "0.5.5.2", "0.5.5.3", 
    "0.5.5.4", "0.5.5.5", "0.5.5.6", "0.5.5.7", "0.5.6.0", "0.5.6.1", "0.5.6.2", 
    "0.5.6.3", "0.5.6.4", "0.5.6.5", "0.5.6.6", "0.5.7.0", "0.5.7.1", "0.5.7.2", 
    "0.5.7.3", "0.5.7.4", "0.5.7.5", "0.5.7.6", "0.5.8.0", "0.5.8.1", "0.5.8.2", 
    "0.5.8.3", "0.5.8.4", "0.5.9.0", "0.6.0.0", "0.6.0.1", "0.6.0.2", "0.6.0.3", 
    "0.6.0.4", "0.6.0.5", "0.6.0.6", "0.6.0.7", "0.6.0.8", "0.6.0.9", "0.6.1.0", 
    "0.6.1.1", "0.6.1.3", "0.6.1.4", "0.6.1.5", "0.6.1.6", "0.6.2.0", "0.6.2.1", 
    "0.6.2.2", "0.6.2.3", "0.6.2.4", "0.6.2.5", "0.6.2.6", "0.6.2.7", "0.6.2.8", 
    "0.6.2.9", "0.6.3.0"
]

def get_testable_releases(n: int) -> List[str]:
    """Returns the last N versions from the curated list."""
    return G4F_VERSIONS[-n:]

async def test_g4f_version(version: str, progress_callback) -> List[str]:
    """Installs, runs, and tests a specific version of gpt4free."""
    progress_callback(f"Installing g4f[all]=={version}...")
    try:
        # Install from PyPI with the [all] extra
        install_command = f"pip install --force-reinstall g4f[all]=={version}"
        subprocess.run(
            [sys.executable, "-m"] + install_command.split(),
            check=True, capture_output=True, text=True
        )
    except subprocess.CalledProcessError as e:
        error_message = e.stderr or e.stdout
        progress_callback(f"Failed to install {version}: {error_message}")
        return []

    progress_callback(f"Starting server for version {version}...")
    # Use the CLI command without --host argument
    server_process = subprocess.Popen(
        ["g4f", "api", "--port", "13377"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )

    # Wait for server to be ready by polling the health check endpoint
    server_ready = False
    # Use the remote server URL
    test_url = "http://localhost:13377/v1/models"
    
    # Increased polling time to 30 seconds
    for i in range(30):
        # Check if the process has terminated unexpectedly
        if server_process.poll() is not None:
            stdout, stderr = server_process.communicate()
            progress_callback(f"Server for {version} terminated unexpectedly.")
            if stderr:
                progress_callback(f"Server error for {version}: {stderr[:200]}")  # Truncate long errors
            break
        try:
            response = requests.get(test_url, timeout=1)
            if response.status_code == 200:
                server_ready = True
                progress_callback(f"Server for {version} is ready.")
                break
        except requests.ConnectionError:
            time.sleep(1)
    
    if not server_ready:
        progress_callback(f"Server for {version} failed to start in time.")
        server_process.terminate()
        server_process.wait()
        return []

    working_models = []
    try:
        # Test the remote server URL
        local_providers = [
            {"base_url": "http://localhost:13377/v1", "name": f"Version {version}", "verify_ssl": False}
        ]
        results = await run_tests(local_providers)
        
        for res_list in results.values():
            for res in res_list:
                if res["status"] == "✅ Works":
                    working_models.append(res["model"])
        
        # Remove duplicates while preserving order
        working_models = list(dict.fromkeys(working_models))
        progress_callback(f"Found {len(working_models)} working models for {version}.")
    
    except Exception as e:
        progress_callback(f"Error testing version {version}: {e}")
    
    finally:
        server_process.terminate()
        server_process.wait()
        progress_callback(f"Server for version {version} stopped.")

    return sorted(working_models)

# --- Streamlit UI ---

# Configure Streamlit page
st.set_page_config(
    page_title="G4F API Checker",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark theme and modern look
st.markdown("""
    <style>
    .stApp {
        background-color: #0e1117;
    }
    div[data-testid="stCodeBlock"] {
        border-radius: 0.5rem;
        border: 1px solid #2d3348;
        background-color: #262730;
    }
    .metric-card {
        background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%);
        padding: 1.5rem;
        border-radius: 0.75rem;
        color: #0e1117;
        text-align: center;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'results' not in st.session_state:
    st.session_state.results = None
if 'testing' not in st.session_state:
    st.session_state.testing = False
if 'progress_messages' not in st.session_state:
    st.session_state.progress_messages = []
if 'version_results' not in st.session_state:
    st.session_state.version_results = None
if 'server_status' not in st.session_state:
    st.session_state.server_status = "stopped"
if 'auto_started' not in st.session_state:
    st.session_state.auto_started = False

# Auto-start server with latest g4f version on first run
if not st.session_state.auto_started:
    st.session_state.auto_started = True
    with st.spinner("🚀 Starting G4F API server..."):
        success, message = st.session_state.g4f_server.start_server("latest")
        if success:
            st.session_state.server_status = "running"
            st.success(f"✅ {message}")
        else:
            st.session_state.server_status = "failed"
            st.error(f"❌ {message}")

# Header
st.title("🔍 G4F API Endpoint Checker")
st.markdown("### Test and validate AI model endpoints across multiple providers")

# Server Status Display
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    if st.session_state.g4f_server.is_server_running():
        st.success(f"🟢 G4F Server Running (Port {st.session_state.g4f_server.server_port})")
        if st.session_state.g4f_server.current_version:
            st.caption(f"Current version: {st.session_state.g4f_server.current_version}")
    else:
        st.error("🔴 G4F Server Stopped")

with col2:
    if st.button("🔄 Restart Server"):
        with st.spinner("Restarting server..."):
            success, message = st.session_state.g4f_server.start_server(st.session_state.g4f_server.current_version)
            if success:
                st.success("✅ Server restarted")
            else:
                st.error(f"❌ {message}")
        st.rerun()

with col3:
    if st.button("⏹️ Stop Server"):
        st.session_state.g4f_server.stop_server()
        st.success("✅ Server stopped")
        st.rerun()

st.divider()

# --- Main App Tabs ---
tab1, tab2, tab3 = st.tabs(["API Endpoint Checker", "Version Comparison", "G4F Version Manager"])

with tab1:
    # Sidebar - Provider Selection
    with st.sidebar:
        st.header("⚙️ Configuration")
        st.markdown("Select providers to test:")
        
        selected_indices = []
        for idx, provider in enumerate(PROVIDERS):
            provider_name = provider.get("name", provider["base_url"])
            requires_key = "🔑" if provider.get("api_key") else "🆓"
            
            if st.checkbox(
                f"{requires_key} {provider_name}",
                value=True,
                key=f"provider_{idx}"
            ):
                selected_indices.append(idx)
        
        st.divider()
        
        # Start Test Button
        if st.button("🚀 Start Testing Endpoints", type="primary", use_container_width=True, disabled=st.session_state.testing):
            if selected_indices:
                st.session_state.testing = True
                st.session_state.progress_messages = []
                st.session_state.results = None
                st.rerun()
            else:
                st.error("Please select at least one provider")

    # Main Content
    if st.session_state.testing:
        # Progress Section
        st.subheader("📊 Testing Progress")
        
        # Progress callback
        def progress_callback(provider_name, status, message):
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_msg = f"[{timestamp}] {provider_name}: {message}"
            st.session_state.progress_messages.append(log_msg)
            print(log_msg)  # Terminal logging
        
        # Run tests
        selected_providers = [PROVIDERS[i] for i in selected_indices]
        
        with st.spinner("Running tests..."):
            results = asyncio.run(run_tests(selected_providers, progress_callback))
            st.session_state.results = results
            st.session_state.testing = False
        
        st.rerun()

    # Display Progress Logs
    if st.session_state.progress_messages:
        with st.expander("📋 Testing Logs", expanded=False):
            for msg in st.session_state.progress_messages:
                st.code(msg, language=None)

    # Display Results
    if st.session_state.results:
        st.divider()
        st.subheader("✅ Test Results")
        
        # Calculate statistics
        all_results = []
        for provider_results in st.session_state.results.values():
            all_results.extend(provider_results)
        
        total_models = len(all_results)
        successful_models = len([r for r in all_results if r['status'] == '✅ Works'])
        failed_models = total_models - successful_models
        
        # Metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f'<div class="metric-card"><h2>{total_models}</h2><p>Total Models</p></div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f'<div class="metric-card" style="background: linear-gradient(135deg, #00ff88 0%, #00cc6e 100%);"><h2>{successful_models}</h2><p>Working Models</p></div>', unsafe_allow_html=True)
        with col3:
            st.markdown(f'<div class="metric-card" style="background: linear-gradient(135deg, #ff4444 0%, #cc0000 100%);"><h2>{failed_models}</h2><p>Failed Models</p></div>', unsafe_allow_html=True)
        
        st.divider()
        
        # Group by provider
        for url, results_list in st.session_state.results.items():
            successful = sorted(
                [r for r in results_list if r['status'] == '✅ Works'],
                key=lambda x: x['model']
            )
            
            if successful:
                provider_name = successful[0].get('provider_name', url)
                
                with st.expander(f"✅ **{provider_name}** ({len(successful)} working models)", expanded=True):
                    st.markdown(f"**Base URL:** `{url}`")
                    
                    # Create a compact, clickable list of models
                    cols_per_row = 3
                    for i in range(0, len(successful), cols_per_row):
                        cols = st.columns(cols_per_row)
                        for j, col in enumerate(cols):
                            if i + j < len(successful):
                                result = successful[i + j]
                                model_name = result['model']
                                with col:
                                    st.code(model_name, language=None)
        
        # Download results as CSV
        st.divider()
        
        # Prepare DataFrame
        df_data = []
        for url, results_list in st.session_state.results.items():
            for result in results_list:
                if result['status'] == '✅ Works':
                    df_data.append({
                        'Provider': result.get('provider_name', url),
                        'Base URL': url,
                        'Model': result['model'],
                        'Status': result['status']
                    })
        
        if df_data:
            df = pd.DataFrame(df_data)
            csv = df.to_csv(index=False)
            
            st.download_button(
                label="📥 Download Results (CSV)",
                data=csv,
                file_name=f"g4f_api_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )

with tab2:
    st.header("🔄 G4F Version Comparison")
    st.markdown("Test working models on recent `gpt4free` releases. This will install different versions and run a local server for each.")
    
    num_releases = st.number_input(
        "Number of recent releases to check:", 
        min_value=1, 
        max_value=len(G4F_VERSIONS), 
        value=5
    )

    if st.button("🔬 Start Version Comparison", type="primary", use_container_width=True):
        st.session_state.version_results = {}
        releases_to_test = get_testable_releases(num_releases)
        
        if releases_to_test:
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for i, version in enumerate(releases_to_test):
                def version_progress_callback(message):
                    status_text.info(message)
                    print(message)

                models = asyncio.run(test_g4f_version(version, version_progress_callback))
                st.session_state.version_results[version] = models
                progress_bar.progress((i + 1) / len(releases_to_test))
            
            status_text.success("Version comparison complete!")
        else:
            st.error("Could not fetch any releases to test.")

    if st.session_state.version_results:
        st.divider()
        st.subheader("🔬 Comparison Results")
        
        for version, models in st.session_state.version_results.items():
            with st.expander(f"**Version {version}** ({len(models)} working models)", expanded=len(models) > 0):
                if models:
                    st.markdown(", ".join(f"`{m}`" for m in models))
                else:
                    st.warning("No working models found for this version.")

with tab3:
    st.header("🔧 G4F Version Manager")
    st.markdown("Manage your local G4F API server and switch between different releases.")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📦 Version Management")
        
        # Version selector
        version_options = ["latest"] + list(reversed(G4F_VERSIONS[-20:]))  # Show last 20 versions
        selected_version = st.selectbox(
            "Select G4F Version:",
            options=version_options,
            index=0 if not st.session_state.g4f_server.current_version else 
                  (version_options.index(st.session_state.g4f_server.current_version) 
                   if st.session_state.g4f_server.current_version in version_options else 0)
        )
        
        # Install and start button
        if st.button("🚀 Install & Start Server", type="primary", use_container_width=True):
            with st.spinner(f"Installing g4f version {selected_version}..."):
                success, message = st.session_state.g4f_server.start_server(selected_version)
                if success:
                    st.success(f"✅ {message}")
                    st.session_state.server_status = "running"
                else:
                    st.error(f"❌ {message}")
                    st.session_state.server_status = "failed"
            st.rerun()
    
    with col2:
        st.subheader("📊 Server Information")
        
        # Current status
        if st.session_state.g4f_server.is_server_running():
            st.success("🟢 Server Status: Running")
            st.info(f"📡 Port: {st.session_state.g4f_server.server_port}")
            if st.session_state.g4f_server.current_version:
                st.info(f"📋 Version: {st.session_state.g4f_server.current_version}")
            
            # Test connection
            if st.button("🧪 Test Connection"):
                try:
                    response = requests.get(f"http://localhost:{st.session_state.g4f_server.server_port}/v1/models", timeout=5)
                    if response.status_code == 200:
                        models = response.json()
                        if isinstance(models, dict) and "data" in models:
                            model_count = len(models["data"])
                        elif isinstance(models, list):
                            model_count = len(models)
                        else:
                            model_count = "Unknown"
                        st.success(f"✅ Connection successful! Found {model_count} models")
                    else:
                        st.error(f"❌ Server responded with status {response.status_code}")
                except Exception as e:
                    st.error(f"❌ Connection failed: {str(e)}")
        else:
            st.error("🔴 Server Status: Stopped")
    
    st.divider()
    
    # Quick Actions
    st.subheader("⚡ Quick Actions")
    
    action_col1, action_col2, action_col3, action_col4 = st.columns(4)
    
    with action_col1:
        if st.button("📥 Install Latest", use_container_width=True):
            with st.spinner("Installing latest g4f..."):
                success, message = st.session_state.g4f_server.install_g4f_version("latest")
                if success:
                    st.success("✅ Latest version installed")
                else:
                    st.error(f"❌ {message}")
    
    with action_col2:
        if st.button("🔄 Restart Current", use_container_width=True):
            with st.spinner("Restarting server..."):
                current_ver = st.session_state.g4f_server.current_version
                success, message = st.session_state.g4f_server.start_server(current_ver)
                if success:
                    st.success("✅ Server restarted")
                else:
                    st.error(f"❌ {message}")
            st.rerun()
    
    with action_col3:
        if st.button("⏹️ Stop Server", use_container_width=True):
            st.session_state.g4f_server.stop_server()
            st.success("✅ Server stopped")
            st.rerun()
    
    with action_col4:
        if st.button("🧹 Force Cleanup", use_container_width=True):
            # Kill any g4f processes that might be running
            try:
                if os.name == 'nt':  # Windows
                    subprocess.run(['taskkill', '/F', '/IM', 'g4f.exe'], capture_output=True)
                    subprocess.run(['taskkill', '/F', '/IM', 'python.exe', '/FI', f'CPUTIME gt 00:00:00'], capture_output=True)
                else:  # Unix-like
                    subprocess.run(['pkill', '-f', 'g4f'], capture_output=True)
                st.success("✅ Cleanup completed")
                st.session_state.g4f_server.server_process = None
                st.session_state.g4f_server.current_version = None
            except Exception as e:
                st.error(f"❌ Cleanup failed: {str(e)}")
            st.rerun()
    
    # Version History
    st.subheader("📜 Available Versions")
    with st.expander("Show all available versions", expanded=False):
        # Display versions in a grid
        versions_per_row = 6
        for i in range(0, len(G4F_VERSIONS), versions_per_row):
            cols = st.columns(versions_per_row)
            for j, col in enumerate(cols):
                if i + j < len(G4F_VERSIONS):
                    version = G4F_VERSIONS[i + j]
                    with col:
                        if st.button(f"v{version}", key=f"ver_{version}", use_container_width=True):
                            with st.spinner(f"Installing version {version}..."):
                                success, message = st.session_state.g4f_server.start_server(version)
                                if success:
                                    st.success(f"✅ Switched to version {version}")
                                else:
                                    st.error(f"❌ {message}")
                            st.rerun()

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #666; padding: 2rem;">
    <p>G4F API Checker | Built with Streamlit</p>
</div>
""", unsafe_allow_html=True)
