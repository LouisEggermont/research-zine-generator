# Research Zine Generator

Een zelfstandige webinterface voor het maken van prachtige zines met behulp van MCP (Model Context Protocol) servers. Upload afbeeldingen, chat met een AI-agent en genereer drukklare PDF zines.

## Features

- 📸 **Afbeeldingengalerij**: Upload en beheer afbeeldingen via een webinterface
- 💬 **AI Chat Interface**: Natuurlijke taalinteractie met LLM-agent
- 📄 **PDF Generatie**: Maak drukklare zines met Typst
- 🎨 **Flexibele Layouts**: Ondersteuning voor tekst, afbeeldingen, grids en afbeelding-tekst combinaties
- 🔧 **MCP Integratie**: Gebruikt Model Context Protocol servers voor uitbreidbaarheid

## Quick Start

### Vereisten

Voordat je het project installeert, zorg ervoor dat je het volgende hebt geïnstalleerd:

- **Python 3.8 - 3.13** (Python 3.14+ wordt nog niet ondersteund vanwege compatibiliteitsproblemen met afhankelijkheden)

  - Download: https://www.python.org/downloads/
  - Beginnersgids: https://wiki.python.org/moin/BeginnersGuide/Download
  - **Aanbevolen**: Python 3.11 of 3.12 voor beste compatibiliteit
  - **Minimum**: Python 3.8 (sommige functies kunnen beperkt zijn)
  - **Opmerking**: Python 3.14 en nieuwer worden nog niet ondersteund omdat packages zoals `pydantic-core` deze nog niet ondersteunen. Als je Python 3.14+ hebt geïnstalleerd, zal het setup script proberen Python 3.13 of 3.12 te vinden als deze beschikbaar zijn.

- **Node.js 18 of hoger**

  - Download: https://nodejs.org/en/download
  - **Aanbevolen**: Node.js 18 of hoger voor volledige compatibiliteit met exif-mcp server

- **Virtuele omgeving** (wordt automatisch aangemaakt door setup script)

### Setup (3 Stappen)

1. **Download of verkrijg de projectbestanden**:

   - Pak de projectbestanden uit naar een directory naar keuze
   - Navigeer naar de projectdirectory: `cd research-zine-generator`

2. **Voer het setup script uit**:

   **Linux/macOS:**

   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

   **Windows (PowerShell):**

   ```powershell
   # Opmerking: Het setup script is een bash script. Op Windows moet je mogelijk:
   # 1. Git Bash, WSL of Cygwin gebruiken om het script uit te voeren
   # 2. Of de Handmatige Setup instructies hieronder volgen
   ```

3. **Stel omgevingsvariabelen in** (vereist voor het opstarten):

   **Linux/macOS:**

   ```bash
   export AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   export AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   **Windows (PowerShell):**

   ```powershell
   $env:AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   $env:AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   > **Opmerking:** De applicatie gebruikt console omgevingsvariabelen, geen `.env` bestanden. Zie `.env.example` voor gedetailleerde setup instructies.

   > **Opmerking over LLM Integratie**: Dit project gebruikt [LangChain](https://docs.langchain.com/) en [mcp-use](https://docs.mcp-use.com/) als framework voor het maken van agents/clients en het orkestreren van meerdere LLM's en MCP servers. De huidige setup is geconfigureerd voor Azure AI Foundry, maar andere LLM providers worden ook ondersteund:
   >
   > - **Azure AI**: Setupgids: https://learn.microsoft.com/en-us/azure/ai-foundry/how-to/develop/langchain
   > - **Andere LLM opties**: OpenAI, Anthropic, Google en open-source modellen (zoals Ollama) worden ondersteund via mcp-use. Zie de [mcp-use LLM integratie documentatie](https://docs.mcp-use.com/python/agent/llm-integration) voor configuratie opties.
   > - **Belangrijk**: Overschakelen naar een andere LLM provider vereist het aanpassen van de code in `agent/ui-agent.py` om de juiste LangChain adapter en configuratie te gebruiken.

4. **Activeer de virtuele omgeving** (vereist voor het opstarten):

   **Linux/macOS:**

   ```bash
   source .venv/bin/activate
   ```

   **Windows (PowerShell):**

   ```powershell
   .venv\Scripts\activate
   ```

   **Windows (Command Prompt):**

   ```cmd
   .venv\Scripts\activate.bat
   ```

   > **Opmerking**: Het setup script activeert automatisch de virtuele omgeving tijdens de setup. Na het sluiten van je terminal of het starten van een nieuwe sessie, moet je deze opnieuw activeren voordat je de applicatie uitvoert.

5. **Start de applicatie**:
   ```bash
   python agent/ui-agent.py
   ```

De webinterface zal beschikbaar zijn op `http://localhost:7860`

## Gedetailleerde Setup Instructies

### Handmatige Setup (als je setup.sh niet gebruikt)

Als je liever handmatig installeert of op Windows werkt zonder bash ondersteuning, volg dan deze stappen:

1. **Maak Python virtuele omgeving**:

   **Linux/macOS:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows (PowerShell):**

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

   **Windows (Command Prompt):**

   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
   ```

2. **Upgrade pip**:

   ```bash
   pip install --upgrade pip
   ```

3. **Installeer Python afhankelijkheden**:

   ```bash
   pip install -r agent/requirements.txt
   ```

4. **Installeer server afhankelijkheden**:

   ```bash
   # Image Resources MCP
   pip install -r servers/image-resources-mcp/requirements.txt

   # Typst MCP Server
   pip install -r servers/typst-mcp-server/requirements.txt

   # Image Analyzer MCP (optioneel, alleen als je het wilt gebruiken)
   pip install -r servers/image-analyzer-mcp/requirements.txt
   ```

5. **Installeer aanvullende Python packages**:

   ```bash
   # Typst (vereist door typst-mcp-server)
   pip install typst==0.14.1

   # gradio-pdf (optioneel maar aanbevolen voor PDF preview)
   pip install gradio-pdf
   ```

6. **Installeer en bouw exif-mcp** (Node.js server):

   ```bash
   cd servers/exif-mcp
   npm install
   npm run build
   cd ../..
   ```

   > **Opmerking**: Als Node.js niet is geïnstalleerd, werkt de exif-mcp server niet. Installeer Node.js 18+ van https://nodejs.org/ indien nodig.

7. **Stel omgevingsvariabelen in** (vereist):

   De applicatie gebruikt **console omgevingsvariabelen**, geen `.env` bestanden. Je moet ze exporteren in je terminal voordat je de applicatie uitvoert.

   **Linux/macOS:**

   ```bash
   export AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   export AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   **Windows (PowerShell):**

   ```powershell
   $env:AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   $env:AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   > **Opmerking:** Zie `.env.example` voor gedetailleerde instructies en permanente setup opties.

## Omgevingsvariabelen

### Vereist (moet worden ingesteld als console omgevingsvariabelen)

- `AZURE_INFERENCE_ENDPOINT`: Je Azure AI endpoint URL
  - Haal dit op van Azure AI Studio of Azure Portal
  - Formaat: `https://your-resource.services.ai.azure.com/models`
  - Als het endpoint iets heeft achter "/models", verwijder dit
- `AZURE_INFERENCE_CREDENTIAL`: Je Azure AI API key
  - Haal dit op van Azure AI Studio of Azure Portal

### Optioneel

> **Opmerking**: Deze omgevingsvariabelen zijn hardcoded in de projectcode. Als je andere waarden wilt gebruiken, moet je de code in `agent/ui-agent.py` direct aanpassen.

- `OLLAMA_BASE_URL`: Ollama server URL (standaard: `http://localhost:11434`)
- `OLLAMA_MODEL`: Ollama model naam (standaard: `llama3.2-vision:11b`)

Deze zijn alleen nodig als je de optionele Image Analyzer MCP Server wilt gebruiken. Als je een ander Ollama model of server wilt gebruiken, moet je de serverconfiguratie in `agent/ui-agent.py` bijwerken.

## MCP Servers

### Hoofdservers (Altijd Ingeschakeld)

- **Image Resources MCP**: Biedt toegang tot afbeeldingen uit de `assets/images/input` directory
- **typst-zine-server**: Genereert zines uit JSON configuraties
- **exif-mcp**: Extraheert afbeelding metadata

### Optionele Servers

Deze servers zijn standaard uitgecommentarieerd in `agent/ui-agent.py`. Om ze in te schakelen:

1. **Image Analyzer MCP Server**: Vereist dat Ollama is geïnstalleerd en actief is

   > **Opmerking**: Deze server is gebaseerd op code van [lucoo01/image-analyzer-mcp](https://github.com/lucoo01/image-analyzer-mcp), maar is aangepast en vertaald voor dit project.

   **Setup Stappen:**

   - Installeer Ollama: https://ollama.ai
   - Haal een vision model op (het model moet vision/afbeelding begrip ondersteunen):
     ```bash
     ollama pull llama3.2-vision:11b
     ```
   - Het standaard Ollama server adres is `http://localhost:11434` (geen configuratie nodig als je de standaard gebruikt)
   - **Belangrijk**: Als je een ander vision model wilt gebruiken, moet je:
     1. Het model ophalen: `ollama pull <model-name>`
     2. De model naam bijwerken in `agent/ui-agent.py` in de Image Analyzer server configuratie
     3. Zorgen dat het model dat je kiest vision mogelijkheden ondersteunt
   - Haal de commentaar weg bij de server configuratie in `agent/ui-agent.py`

2. **imagesorcery-mcp**: Vereist aparte installatie

   > **Opmerking**: `imagesorcery-mcp` kan niet worden geïnstalleerd via reguliere `pip`. Het moet worden geïnstalleerd met `pipx` of andere alternatieve methoden.

   **Installatie met pipx** (aanbevolen):

   ```bash
   pipx install imagesorcery-mcp
   ```

   **Post-installatie setup** (vereist):

   ```bash
   imagesorcery-mcp --post-install
   ```

   Deze stap is cruciaal - het downloadt de vereiste modellen en probeert het clip Python package van GitHub te installeren.

   **Alternatieve installatiemethoden**: Zie de [imagesorcery-mcp repository](https://github.com/sunriseapps/imagesorcery-mcp) voor andere installatie opties.

   Na installatie, haal de commentaar weg bij de server configuratie in `agent/ui-agent.py`

## Gebruik

1. **Upload Afbeeldingen**: Gebruik de upload knop om afbeeldingen toe te voegen aan de galerij
2. **Chat met AI**: Vraag de AI om een zine te maken, bijvoorbeeld:
   - "Maak een zine met al mijn afbeeldingen"
   - "Maak een foto essay zine met bijschriften"
   - "Genereer een zine met een grid layout"
3. **Download PDF**: Zodra gegenereerd, verschijnt de PDF in het preview paneel voor download

## Project Structuur

```
research-zine-generator/
├── agent/
│   ├── ui-agent.py          # Hoofd Gradio applicatie (Python)
│   └── requirements.txt     # Python afhankelijkheden
├── assets/
│   └── images/
│       └── input/           # Upload afbeeldingen hier (of via UI)
├── servers/
│   ├── image-resources-mcp/ # Afbeelding resource server (Python)
│   ├── typst-mcp-server/    # Zine generatie server (Python)
│   ├── exif-mcp/            # Afbeelding metadata server (TypeScript/Node.js)
│   └── image-analyzer-mcp/  # Afbeelding analyse server (Python, optioneel)
├── examples/                # Voorbeeld zine configuraties (JSON)
├── logs/                    # Log bestanden van MCP servers
├── .env.example            # Omgevingsvariabele template (alleen referentie)
├── setup.sh                # Geautomatiseerd setup script (Bash)
└── README.md               # Dit bestand

Taal Breakdown:
- Python: agent/, servers/image-resources-mcp/, servers/typst-mcp-server/, servers/image-analyzer-mcp/
- TypeScript/Node.js: servers/exif-mcp/
- Bash: setup.sh
- JSON: examples/
```

## Probleemoplossing

### "Python virtuele omgeving niet gevonden"

- Voer `python3 -m venv .venv` uit om de virtuele omgeving aan te maken
- Zorg dat je in de project root directory bent

### "Server niet gevonden" fouten

- Zorg dat alle server directories bestaan in `servers/`
- Voer het setup script uit om afhankelijkheden te installeren
- Voor exif-mcp, zorg dat `npm run build` succesvol was

### "AZURE_INFERENCE_ENDPOINT niet ingesteld"

- **Belangrijk**: Deze applicatie gebruikt **console omgevingsvariabelen**, geen `.env` bestanden
- Stel de omgevingsvariabelen in je terminal in voordat je de applicatie uitvoert:
  - **Linux/macOS**: `export AZURE_INFERENCE_ENDPOINT="..."` en `export AZURE_INFERENCE_CREDENTIAL="..."`
  - **Windows (PowerShell)**: `$env:AZURE_INFERENCE_ENDPOINT="..."` en `$env:AZURE_INFERENCE_CREDENTIAL="..."`
- Verifieer dat de waarden correct zijn (gebruik aanhalingstekens in het export/set commando)
- Zie de sectie "Omgevingsvariabelen" hierboven voor gedetailleerde instructies

### PDF verschijnt niet na generatie

- Controleer de `servers/typst-mcp-server/output/` directory
- Zoek naar foutmeldingen in de chat interface
- Verifieer dat Typst is geïnstalleerd: `pip install typst`

### Poort 7860 al in gebruik

- Verander de poort in `agent/ui-agent.py`:
  ```python
  demo.launch(server_port=7861)  # Gebruik een andere poort
  ```

## Ontwikkeling

### Nieuwe MCP Servers Toevoegen

1. Voeg server directory toe aan `servers/`
2. Installeer server afhankelijkheden
3. Voeg server configuratie toe aan `agent/ui-agent.py` in het `mcpServers` dict

### Testen

Test individuele MCP servers met behulp van de MCP Inspector:

**Python servers:**

```bash
# Typst MCP Server
npx @modelcontextprotocol/inspector python servers/typst-mcp-server/server.py

# Image Resources MCP
npx @modelcontextprotocol/inspector python servers/image-resources-mcp/server.py

# Image Analyzer MCP (indien ingeschakeld)
npx @modelcontextprotocol/inspector python servers/image-analyzer-mcp/image_analyzer_server.py
```

**Node.js servers:**

```bash
# exif-mcp
npx @modelcontextprotocol/inspector node servers/exif-mcp/dist/server.js
```

## Officiële Documentatie

Links naar officiële documentatie voor de technologieën die in dit project worden gebruikt:

- **mcp-use**: Framework voor het maken van agents/clients en het orkestreren van MCP servers
  - https://docs.mcp-use.com/home
- **FastMCP**: Fast Model Context Protocol server framework
  - https://gofastmcp.com/
- **Ollama**: Voor het draaien van lokale LLM modellen (optioneel, voor Image Analyzer MCP)
  - https://docs.ollama.com/
- **Gradio**: Web interface framework
  - https://www.gradio.app/docs/python-client/introduction
- **LangChain**: LLM framework gebruikt voor agent orkestratie
  - https://docs.langchain.com/

