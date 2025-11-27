# Spotify MCP Server

An MCP server that lets Claude create and manage Spotify playlists.

## What It Does

- 🔍 Search for multiple songs at once
- 📝 Create playlists on your Spotify account
- ➕ Add tracks to playlists
- 👤 View your Spotify profile info

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Spotify API Credentials

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Create a new app
3. Get your Client ID and Client Secret
4. Set Redirect URI to: `http://127.0.0.1:8080/callback`

### 3. Configure Claude Desktop

Add this to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "spotify": {
      "command": "python3",
      "args": ["/path/to/spotify-mcp/server.py"],
      "env": {
        "SPOTIFY_CLIENT_ID": "your_client_id",
        "SPOTIFY_CLIENT_SECRET": "your_client_secret",
        "SPOTIFY_REDIRECT_URI": "http://127.0.0.1:8080/callback"
      }
    }
  }
}
```

### 4. Restart Claude Desktop

The first time you use it, a browser will open for Spotify authentication.

## Usage Examples

**Create a workout playlist:**
> "Create a playlist called 'Gym Mix' and add some high-energy songs"

**Search for specific songs:**
> "Search for these songs: Bohemian Rhapsody by Queen, Hotel California by Eagles, Mr. Brightside by The Killers"

**Build a themed playlist:**
> "Make me a chill study playlist with 15-20 lo-fi songs"

## Tools Available

- `getUserInfo` - Get your Spotify account info
- `searchTracks` - Search for multiple songs (up to 20 queries at once)
- `createPlaylist` - Create a new playlist
- `addTracksToPlaylist` - Add tracks to a playlist

## Notes

- Playlists are private by default
- OAuth tokens are cached in `.spotify_cache`
- Requires internet connection

