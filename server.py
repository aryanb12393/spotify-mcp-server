import os
import asyncio
from typing import Any, Sequence
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import sys

# use environment variables for credentials
SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI = os.environ.get("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8080/callback")

# cache the oauth token
CACHE_PATH = os.path.join(os.path.dirname(__file__), ".spotify_cache")

# Spotify scopes needed for playlist creation and modification
SCOPES = "playlist-modify-public playlist-modify-private user-read-private user-read-email"


# auth scaffolding
def get_spotify_client():

    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        sys.exit("spotify credentials not found")

    auth_manager = SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope=SCOPES,
        cache_path=CACHE_PATH,
        open_browser=True
    )
    
    return spotipy.Spotify(auth_manager=auth_manager)

# creates MCP server
server = Server("spotify-server")

@server.list_tools()
async def list_tools() -> list[Tool]:

    return [
        Tool(
            name="getUserInfo",
            description="Get info about the user",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="searchTracks",
            description="Search for tracks on Spotify. Can search for multiple songs at once by providing a list of queries.",
            inputSchema={
                "type": "object",
                "properties": {
                    "queries": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of search queries (e.g., ['Bohemian Rhapsody Queen', 'Hotel California Eagles'])"
                    },
                    "limit_per_query": {
                        "type": "number",
                        "description": "Number of results to return per query (default: 3, max: 10)",
                        "default": 3
                    }
                },
                "required": ["queries"]
            }
        ),
        Tool(
            name="createPlaylist",
            description="Create a playlist for the user",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the playlist"
                    },
                    "description": {
                        "type": "string",
                        "description": "Optional description for the playlist"
                    },
                    "public": {
                        "type": "boolean",
                        "description": "Whether the playlist should be public (default: false)",
                        "default": False
                    }
                },
                "required": ["name"]
            }
        ),
        Tool(
            name="addTracksToPlaylist",
            description="Adds tracks to a playlist",
            inputSchema={
                "type": "object",
                "properties": {
                    "playlist_id": {
                        "type": "string",
                        "description": "Spotify playlist ID (get from createPlaylist)"
                    },
                    "track_uris": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of Spotify track URIs to add (e.g., ['spotify:track:xxx', 'spotify:track:yyy'])"
                    }
                },
                "required": ["playlist_id", "track_uris"]
            }
        )
    ]

def get_user_info(sp: spotipy.Spotify) -> str:
    """Get user information and return as formatted string."""
    user = sp.current_user()
    info_parts = [
        "🎵 Spotify User Information",
        f"\nDisplay Name: {user.get('display_name', 'N/A')}",
        f"Email: {user.get('email', 'N/A')}",
        f"User ID: {user.get('id', 'N/A')}",
        f"Country: {user.get('country', 'N/A')}",
        f"Followers: {user.get('followers', {}).get('total', 0):,}",
        f"Product: {user.get('product', 'N/A')}",
        f"\nProfile URL: {user.get('external_urls', {}).get('spotify', 'N/A')}"
    ]
    return "\n".join(info_parts)


def search_tracks(sp: spotipy.Spotify, queries: list[str], limit_per_query: int) -> str:
    """Search for multiple tracks and return formatted results grouped by query."""
    all_results = []
    
    for query in queries:
        results = sp.search(q=query, type="track", limit=limit_per_query)
        tracks = results.get("tracks", {}).get("items", [])
        
        if not tracks:
            all_results.append({
                "query": query,
                "tracks": [],
                "found": False
            })
        else:
            all_results.append({
                "query": query,
                "tracks": tracks,
                "found": True
            })
    
    # Format results
    result_parts = [
        f"🔍 Search Results for {len(queries)} quer{'y' if len(queries) == 1 else 'ies'}\n",
        "=" * 80
    ]
    
    for search_result in all_results:
        query = search_result["query"]
        tracks = search_result["tracks"]
        
        result_parts.append(f"\n🎵 Query: '{query}'")
        
        if not tracks:
            result_parts.append("   ❌ No tracks found")
        else:
            result_parts.append(f"   ✅ Found {len(tracks)} track(s)")
            result_parts.append("   " + "-" * 76)
            
            for i, track in enumerate(tracks, 1):
                artists = ", ".join([artist["name"] for artist in track["artists"]])
                album = track["album"]["name"]
                uri = track["uri"]
                duration_ms = track["duration_ms"]
                duration_min = duration_ms // 60000
                duration_sec = (duration_ms % 60000) // 1000
                
                result_parts.append(f"   {i}. {track['name']}")
                result_parts.append(f"      Artist(s): {artists}")
                result_parts.append(f"      Album: {album}")
                result_parts.append(f"      Duration: {duration_min}:{duration_sec:02d}")
                result_parts.append(f"      URI: {uri}")
                if i < len(tracks):
                    result_parts.append("")
    
    result_parts.append("\n" + "=" * 80)
    
    # Summary
    total_found = sum(1 for r in all_results if r["found"])
    result_parts.append(f"Summary: {total_found}/{len(queries)} quer{'y' if len(queries) == 1 else 'ies'} returned results")
    
    return "\n".join(result_parts)


def create_playlist(sp: spotipy.Spotify, name: str, description: str = "", public: bool = False) -> str:
    """Create a new playlist and return formatted result."""
    user = sp.current_user()
    user_id = user["id"]
    
    playlist = sp.user_playlist_create(
        user=user_id,
        name=name,
        public=public,
        description=description
    )
    
    result_parts = [
        "✅ Playlist created successfully!",
        f"\nPlaylist Name: {playlist['name']}",
        f"Playlist ID: {playlist['id']}",
        f"Public: {playlist['public']}",
        f"Description: {playlist.get('description', 'N/A')}",
        f"\n🔗 Playlist URL: {playlist['external_urls']['spotify']}"
    ]
    
    return "\n".join(result_parts)


def add_tracks_to_playlist(sp: spotipy.Spotify, playlist_id: str, track_uris: list[str]) -> str:
    """Add tracks to a playlist and return formatted result."""
    # Validate URIs
    invalid_uris = [uri for uri in track_uris if not uri.startswith("spotify:track:")]
    if invalid_uris:
        return f"❌ Error: Invalid track URIs found. Must start with 'spotify:track:'. Invalid: {invalid_uris}"
    
    # Add tracks to playlist
    sp.playlist_add_items(playlist_id, track_uris)
    
    # Get playlist info
    playlist = sp.playlist(playlist_id)
    
    result_parts = [
        f"✅ Added {len(track_uris)} track(s) to playlist!",
        f"\nPlaylist: {playlist['name']}",
        f"Total tracks now: {playlist['tracks']['total']}",
        f"\n🔗 Playlist URL: {playlist['external_urls']['spotify']}"
    ]
    
    return "\n".join(result_parts)

@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> Sequence[TextContent]:
    """Handle tool calls and delegate to helper functions."""
    try:
        sp = get_spotify_client()
        
        if name == "getUserInfo":
            result = get_user_info(sp)
            return [TextContent(type="text", text=result)]
        
        elif name == "searchTracks":
            queries = arguments.get("queries", [])
            limit_per_query = min(arguments.get("limit_per_query", 3), 10)
            
            if not queries or not isinstance(queries, list):
                return [TextContent(type="text", text="❌ Error: 'queries' must be a non-empty list of search strings")]
            
            # Limit total number of queries to prevent abuse
            if len(queries) > 20:
                return [TextContent(type="text", text="❌ Error: Maximum 20 queries allowed per request")]
            
            result = search_tracks(sp, queries, limit_per_query)
            return [TextContent(type="text", text=result)]
        
        elif name == "createPlaylist":
            name_arg = arguments.get("name", "")
            description = arguments.get("description", "")
            public = arguments.get("public", False)
            
            if not name_arg:
                return [TextContent(type="text", text="❌ Error: 'name' parameter is required")]
            
            result = create_playlist(sp, name_arg, description, public)
            return [TextContent(type="text", text=result)]
        
        elif name == "addTracksToPlaylist":
            playlist_id = arguments.get("playlist_id", "")
            track_uris = arguments.get("track_uris", [])
            
            if not playlist_id:
                return [TextContent(type="text", text="❌ Error: 'playlist_id' parameter is required")]
            
            if not track_uris or not isinstance(track_uris, list):
                return [TextContent(type="text", text="❌ Error: 'track_uris' must be a non-empty list")]
            
            result = add_tracks_to_playlist(sp, playlist_id, track_uris)
            return [TextContent(type="text", text=result)]
        
        else:
            return [TextContent(type="text", text=f"❌ Error: Unknown tool '{name}'")]
    
    except spotipy.exceptions.SpotifyException as e:
        return [TextContent(type="text", text=f"❌ Spotify API Error: {str(e)}")]
    except Exception as e:
        return [TextContent(type="text", text=f"❌ Error: {str(e)}")]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())

