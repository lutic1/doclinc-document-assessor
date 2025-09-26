
# 🚀 Docling AI - Setup Instructions

Welcome! This guide will walk you through setting up the Docling AI document processing system. Just follow the five simple steps below to get started.

## 🏁 Getting Started (5 Simple Steps)

This section is for everyone. Follow these steps in order to get the application running.

---

### **Step 1: Get the Code**

First, you need to download the project files. Open your terminal, and run this command to clone the repository and navigate into the new folder.

```bash
git clone [https://github.com/lutic/doclinc-document-assessor.git](https://github.com/lutic/doclinc-document-assessor.git)
cd doclinc-document-assessor
````

-----

### **Step 2: Install Everything You Need**

Next, install all the required Python packages. This single command handles everything.

**Note:** This step may take 5-10 minutes as it downloads and installs several libraries.

```bash
pip install -r Backend/requirements.txt
```

-----

### **Step 3: Get Your Free API Key**

The AI features are powered by Google's Gemini. You'll need a free API key.

1.  Go to **[Google AI Studio](https://makersuite.google.com/app/apikey)**.
2.  Click the "**Create API Key**" button.
3.  **Copy** the key it gives you (it will look something like `AIzaSy...`). You'll need it in the next step.

-----

### **Step 4: Configure the Application**

Now, you need to tell the application what your API key is.

1.  First, create a configuration file by copying the example template:

    ```bash
    cp Backend/.env.example Backend/.env
    ```

2.  Now, open the new `Backend/.env` file in a text editor.

3.  Find the line that says `GEMINI_API_KEY=` and paste your key directly after it.

    **It should look like this:**

    ```
    GEMINI_API_KEY=AIzaSyYourActualKeyHere
    ```

4.  Save and close the file.

-----

### **Step 5: Run the Application\! 🎉**

You're all set\! Run the following commands to start the server.

```bash
cd Backend
python api_server.py
```

You'll see some text in your terminal indicating the server has started.

**Open your web browser and go to: [http://localhost:8000](https://www.google.com/search?q=http://localhost:8000)**

You should now see the Docling AI web interface, ready for you to upload documents.

-----

## 🔧 For Advanced Users

This section contains optional information for development, customization, and deployment.

### **Custom Configuration**

You can customize the server's behavior by editing the `Backend/.env` file.

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *required* | Your Google AI Studio API key. |
| `HOST` | `0.0.0.0` | Server host address. |
| `PORT` | `8000` | Server port. |
| `DEBUG` | `true` | Enables debug mode and more detailed logs. |
| `DEFAULT_THREADS` | `4` | CPU threads used for document processing. |
| `MAX_THREADS` | `16` | Maximum allowed threads via the UI. |
| `MAX_FILE_SIZE_MB` | `50` | Maximum upload file size in megabytes. |
| `DOCUMENT_TIMEOUT` | `300` | Processing timeout in seconds. |

### **Development & Testing**

  * **Start the development server (with auto-reload):**
    ```bash
    cd Backend
    uvicorn api_server:app --reload
    ```
  * **Run automated tests:**
    ```bash
    python run_tests.py
    ```
  * **Access API Documentation:**
      * **Swagger UI:** `http://localhost:8000/docs`
      * **ReDoc:** `http://localhost:8000/redoc`

### **Project Structure**

```
doclinc-document-assessor/
├── Backend/                 # Server code
│   ├── api_server.py       # 🔥 Main production server
│   ├── .env                # 🔐 Your local configuration (API keys, etc.)
│   ├── requirements.txt    # 📦 Python dependencies
│   └── ...
├── Frontend/               # Web interface files
│   ├── Frontend.html       # 🌐 Main web application
│   └── ...
├── INSTRUCTIONS.md         # 📖 This setup guide
└── README.md              # 📚 Detailed project documentation
```

### **Production Deployment**

For running this in a production environment, you should use a robust server like `gunicorn` and place it behind a reverse proxy like `nginx`.

1.  **Set `DEBUG=false`** in your `.env` file.
2.  **Install Gunicorn:**
    ```bash
    pip install gunicorn
    ```
3.  **Run the app with multiple workers:**
    ```bash
    gunicorn -w 4 -k uvicorn.workers.UvicornWorker api_server:app
    ```

-----

## 🐛 Troubleshooting

If you run into issues, check these common solutions.

#### **Issue: `pip install` fails or dependency conflicts.**

  * **Solution:** Use a Python virtual environment. This isolates the project's dependencies from your system.
    ```bash
    # Create a virtual environment
    python -m venv venv

    # Activate it (Linux/Mac)
    source venv/bin/activate
    # Or activate it (Windows)
    .\venv\Scripts\activate

    # Now, run the install command again
    pip install -r Backend/requirements.txt
    ```

#### **Issue: Server won't start, complains "address already in use".**

  * **Solution:** Port 8000 is already being used by another application. You can either stop the other application or change the port for this one by editing the `PORT` variable in your `Backend/.env` file.
    ```
    PORT=8001
    ```

#### **Issue: Errors related to the Gemini API key.**

  * **Solution:** Double-check that you have copied the **entire** API key into the `Backend/.env` file and that there are no extra spaces or characters. The key should start with `AIzaSy`.

-----

## ✅ Success Checklist

If you've completed these steps, you're ready to go\!

  - [ ] Python 3.8+ is installed.
  - [ ] You have cloned the repository.
  - [ ] All dependencies are installed via `pip`.
  - [ ] Your Gemini API key is correctly placed in the `.env` file.
  - [ ] The server starts successfully when you run `python api_server.py`.
  - [ ] You can access the web interface at `http://localhost:8000`.
  - [ ] You are able to upload and process a document.