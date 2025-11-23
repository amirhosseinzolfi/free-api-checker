# G4F API Checker

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.28%2B-FF4B4B.svg)](https://streamlit.io)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A comprehensive Streamlit application for testing and managing G4F (GPT4Free) API endpoints with automatic server management, version comparison, and multi-provider testing capabilities.

## 🌟 Features

### 🔍 API Endpoint Checker
- **Multi-Provider Testing**: Test multiple AI model providers simultaneously
- **Comprehensive Coverage**: Support for Groq, Ollama, Pollinations AI, Nvidia, Gemini, Azure, and more
- **Local & Remote**: Test both local instances and remote G4F servers
- **Real-Time Tracking**: Live progress tracking with detailed logging
- **Export Results**: Download test results as CSV for analysis
- **Smart Filtering**: Filter and organize results by provider and status

### 🔄 Version Comparison
- **Version Benchmarking**: Compare working models across different G4F releases
- **Automated Testing**: Automatic installation and testing of multiple versions
- **Historical Analysis**: Track changes in model availability across versions
- **Performance Insights**: Identify the most stable G4F versions

### 🔧 G4F Version Manager
- **Auto-Start Server**: Automatically launches G4F API server on port 13377
- **Version Switching**: One-click switching between G4F releases
- **Lifecycle Management**: Full control over server start, stop, and restart
- **Version Library**: Access to 100+ curated G4F versions
- **Health Monitoring**: Real-time server status and connection testing
- **Process Control**: Force cleanup of stuck G4F processes

## 📋 Prerequisites

- Python 3.8 or higher
- pip package manager
- Virtual environment (recommended)
- 2GB+ free RAM
- Internet connection for API testing

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/amirhosseinzolfi/free-api-checker.git
cd free-api-checker
```

### 2. Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and configure your API keys:

```bash
cp .env.example .env
```

Edit `.env` file with your API keys:

```env
# G4F API Keys
G4F_API_KEY=your_g4f_api_key_here
AZURE_API_KEY=your_azure_api_key_here
GPT_OSS_120B_API_KEY=your_gpt_oss_api_key_here

# Server Configuration
G4F_SERVER_PORT=13377
```

> **Note**: The app works without API keys for free providers. API keys are only needed for premium endpoints.

### 5. Run the Application

```bash
# Using the launcher script (recommended)
python start_app.py

# Or directly with Streamlit
streamlit run api-checker.py --server.port 8502
```

The app will automatically:
1. ✅ Load environment variables from `.env`
2. ✅ Start a G4F API server on port 13377
3. ✅ Install the latest G4F version (if not present)
4. ✅ Open the web interface in your browser

## 📖 Usage Guide

### Testing API Endpoints

1. **Select Providers**: In the sidebar, check the providers you want to test
2. **Start Testing**: Click "🚀 Start Testing Endpoints"
3. **Monitor Progress**: Watch real-time logs in the progress section
4. **View Results**: See working models organized by provider
5. **Export Data**: Download results as CSV for further analysis

### Version Comparison

1. **Navigate to Tab**: Click on "Version Comparison" tab
2. **Select Count**: Choose how many recent versions to test (1-100)
3. **Start Comparison**: Click "🔬 Start Version Comparison"
4. **Wait for Results**: The app will automatically install and test each version
5. **Analyze Results**: Compare working models across versions

### Managing G4F Server

1. **Go to Version Manager**: Click on "G4F Version Manager" tab
2. **Select Version**: Choose from dropdown (latest or specific version)
3. **Install & Start**: Click "🚀 Install & Start Server"
4. **Control Server**: Use quick actions to restart, stop, or cleanup

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `G4F_API_KEY` | API key for G4F V1 endpoint | - | No |
| `AZURE_API_KEY` | API key for Azure endpoint | - | No |
| `GPT_OSS_120B_API_KEY` | API key for GPT OSS 120B | - | No |
| `G4F_SERVER_PORT` | Port for local G4F server | 13377 | No |

### Port Configuration

- **G4F Server**: Port 13377 (configurable via `.env`)
- **Streamlit App**: Port 8502 (default) or 8501
- **Make sure ports are not blocked by firewall**

## 🏗️ Project Structure

```
free-api-checker/
├── api-checker.py          # Main application file
├── api-checker-backup.py   # Backup version
├── start_app.py            # Launcher script
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (not in git)
├── .env.example           # Example environment file
├── .gitignore             # Git ignore rules
├── README.md              # This file
└── activate_venv.sh       # Virtual environment activation script
```

## 🔍 Troubleshooting

### Server Won't Start

```bash
# Check if port is already in use
netstat -ano | findstr :13377  # Windows
lsof -i :13377                 # Linux/Mac

# Force cleanup
# Use "Force Cleanup" button in app, or manually:
taskkill /F /IM g4f.exe       # Windows
pkill -f g4f                  # Linux/Mac
```

### Installation Issues

```bash
# Upgrade pip
pip install --upgrade pip

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall

# Try a different G4F version from the manager
```

### Import Errors

```bash
# Make sure virtual environment is activated
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install python-dotenv
pip install python-dotenv
```

### API Key Issues

- Check that `.env` file exists in the project root
- Verify API keys are properly formatted (no extra spaces)
- Free providers don't require API keys
- Premium endpoints need valid API keys

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes:

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🔗 Links

- **Repository**: [https://github.com/amirhosseinzolfi/free-api-checker](https://github.com/amirhosseinzolfi/free-api-checker)
- **Issues**: [Report a Bug](https://github.com/amirhosseinzolfi/free-api-checker/issues)
- **G4F Project**: [gpt4free](https://github.com/xtekky/gpt4free)

## 🙏 Acknowledgments

- [GPT4Free](https://github.com/xtekky/gpt4free) - The underlying API framework
- [Streamlit](https://streamlit.io) - Web application framework
- All the AI providers tested by this tool

## 📞 Support

If you encounter any issues or have questions:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Search [existing issues](https://github.com/amirhosseinzolfi/free-api-checker/issues)
3. Create a [new issue](https://github.com/amirhosseinzolfi/free-api-checker/issues/new) with details

---

**Made with ❤️ by [Amir Hossein Zolfi](https://github.com/amirhosseinzolfi)**
