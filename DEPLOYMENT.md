# Deploy The Smart OOS App Online

`http://localhost:8501` only works on your own laptop. To share the app on WhatsApp, deploy it online and send the public URL.

## Recommended: Streamlit Community Cloud

## Step 1: Create A GitHub Repository

1. Go to GitHub.
2. Create a new repository.
3. Suggested name: `smart-oos-investigation-assistant`.
4. Upload these project files and folders:

```text
app.py
requirements.txt
README.md
.streamlit/
src/
docs/
scripts/
```

Do not upload:

```text
data/
__pycache__/
streamlit-server.log
streamlit.log
streamlit.err.log
```

## Step 2: Deploy On Streamlit Cloud

1. Go to Streamlit Community Cloud.
2. Sign in with GitHub.
3. Click New app.
4. Select your repository.
5. Set main file path to:

```text
app.py
```

6. Click Deploy.

## Step 3: Share The Public Link

After deployment, Streamlit will give you a link like:

```text
https://smart-oos-investigation-assistant.streamlit.app
```

That is the link you can send on WhatsApp.

## Important Notes

- The deployed app is for learning and portfolio demonstration.
- SQLite data on free hosting may reset or behave differently depending on the hosting service.
- Do not upload real patient, product, batch, or company confidential data.
- Keep the disclaimer visible because this is not a validated GMP production system.

## Alternative Hosting Options

You can also deploy on:

- Render
- Railway
- Hugging Face Spaces

For easiest sharing, Streamlit Community Cloud is the simplest option.

