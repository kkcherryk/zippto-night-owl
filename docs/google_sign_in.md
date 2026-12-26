# Google sign-in on the dashboard

Signing in is optional. Every page opens without it, and the button stays hidden until the steps below are done.

1. Open Google Cloud Console > APIs & Services > Credentials for the project that already runs the website's sign-in.
2. Open the OAuth client named "Web client". Under "Authorised redirect URIs" add
   `https://zippto-nightowl-kkcherryk.streamlit.app/oauth2callback` and save.
3. In Streamlit Cloud open the app's Settings > Secrets and paste this, with your own values. Never put them in the repository.

```toml
[auth]
redirect_uri = "https://zippto-nightowl-kkcherryk.streamlit.app/oauth2callback"
cookie_secret = "a long random text"
client_id = "from the Web client page"
client_secret = "from the Web client page"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```
