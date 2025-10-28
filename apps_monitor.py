import requests
import time
from datetime import datetime
import json
import os

WEBHOOK_URL = "https://discord.com/api/webhooks/1432764881253437522/nOe9Juk7ODmRBTTdByZ9zedHcUD4NRQ0gcWjMgPL67HjfJRFOmtcx7obirvxIk3z91Fa"
API_URL = "https://dev.fun/api/home.listProjects"
POLL_INTERVAL = 10

seen_ids = set()

def get_apps():
    try:
        params = {
            "input": json.dumps({
                "json": {
                    "limit": 21,
                    "search": "",
                    "sortBy": "created_on",
                    "sortOrder": "desc",
                    "type": "all",  # Get all projects, then filter for apps
                    "direction": "forward"
                }
            })
        }
        response = requests.get(API_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        all_items = data.get("result", {}).get("data", {}).get("json", {}).get("items", [])
        
        # Filter for apps only (projects that are not tokens)
        apps = []
        for item in all_items:
            # Check if it's an app (not a token project)
            if item.get("type") == "app" or (item.get("type") != "token" and not item.get("token")):
                apps.append(item)
        
        return apps
    except Exception as e:
        print(f"Error: {e}")
        return []

def send_notification(app):
    try:
        description = app.get("oneliner", app.get("description", "No description"))[:500]
        
        # Get app image if available
        app_image = None
        if app.get("image"):
            app_image = app.get("image")
        
        embed = {
            "title": f"NEW APP ALERT: {app.get('name', 'Unknown')}",
            "description": description,
            "color": 3447003,  # Blue color for apps (different from green for tokens)
            "timestamp": datetime.utcnow().isoformat(),
            "fields": []
        }
        
        # Add thumbnail if image is available
        if app_image:
            embed["thumbnail"] = {"url": app_image}
        
        # Always add project URL field first
        project_url = f"https://dev.fun/project/{app.get('id', '')}"
        embed["fields"].append({
            "name": "App",
            "value": f"[View App]({project_url})",
            "inline": False
        })
        
        # Add app-specific information
        app_type = app.get("type", "Unknown")
        embed["fields"].append({
            "name": "App Type",
            "value": app_type.title(),
            "inline": True
        })
        
        # Add category if available
        category = app.get("category")
        if category:
            embed["fields"].append({
                "name": "Category",
                "value": category,
                "inline": True
            })
        
        # Add social links if available
        app_website = app.get("website")
        app_twitter = app.get("twitter")
        if app_website or app_twitter:
            links_value = ""
            if app_website:
                links_value += f"[Website]({app_website})"
            if app_twitter:
                if links_value:
                    links_value += " | "
                links_value += f"[Twitter]({app_twitter})"
            
            embed["fields"].append({
                "name": "Links",
                "value": links_value,
                "inline": False
            })
        
        # Add user info
        user_info = app.get("user", {})
        creator = user_info.get("username") or user_info.get("displayName", "Unknown")
        embed["fields"].append({
            "name": "Created By",
            "value": creator,
            "inline": True
        })
        
        created_at = app.get("createdAt", "")
        if created_at:
            embed["fields"].append({
                "name": "Created",
                "value": created_at[:10],
                "inline": True
            })
        
        # Add tech stack if available
        tech_stack = app.get("techStack", [])
        if tech_stack:
            tech_string = ", ".join(tech_stack[:5])  # Limit to first 5 technologies
            if len(tech_stack) > 5:
                tech_string += "..."
            embed["fields"].append({
                "name": "Tech Stack",
                "value": tech_string,
                "inline": False
            })
        
        payload = {"embeds": [embed]}
        response = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        return response.status_code == 204
        
    except Exception as e:
        print(f"Error: {e}")
        return False

def monitor():
    print("="*60)
    print("DEV.FUN APPS MONITOR - CLOUD DEPLOYMENT")
    print(f"Polling every {POLL_INTERVAL} seconds...")
    print("="*60)
    print()
    
    initial_apps = get_apps()
    for app in initial_apps:
        if app.get("id"):
            seen_ids.add(app.get("id"))
    print(f"Initial load: {len(initial_apps)} apps tracked. Monitoring...")
    print()
    
    while True:
        try:
            apps = get_apps()
            new_apps = []
            
            for app in apps:
                app_id = app.get("id")
                if app_id and app_id not in seen_ids:
                    new_apps.append(app)
                    seen_ids.add(app_id)
            
            if new_apps:
                print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] *** NEW APP DETECTED ***")
                for app in new_apps:
                    send_notification(app)
                    print(f"Sent notification: {app.get('name', 'Unknown')}")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Monitoring...")
                
        except Exception as e:
            print(f"Error: {e}")
        
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    monitor()
