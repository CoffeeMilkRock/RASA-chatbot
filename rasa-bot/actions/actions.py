import os
import json

import aiohttp
from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher


API_BASE = os.getenv("EMBED_API_BASE", "http://localhost:8000")


# rasa-bot/actions/actions.py
class ActionUpdatePropertyEmbedding(Action):
    def name(self) -> Text:
        return "action_update_property_embedding"

    async def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        txt = tracker.latest_message.get("text") or ""
        payload = None
        try:
            start = txt.find("{"); end = txt.rfind("}")
            if start != -1 and end != -1 and end > start:
                payload = json.loads(txt[start:end+1])
        except Exception:
            payload = None

        if not payload:
            dispatcher.utter_message(text="I couldn't find a valid JSON payload. Please paste the property JSON.")
            return []

        url = f"{API_BASE}/api/v2/property/embedding"
        async with aiohttp.ClientSession() as session:
            async with session.put(url, json=payload) as resp:
                if resp.status >= 400:
                    text = await resp.text()
                    dispatcher.utter_message(text=f"Update failed: {resp.status} {text}")
                else:
                    data = await resp.json()
                    # New shape: { message, unitId, success, additionalProp1? }
                    msg = data.get("message") or "Embedding updated."
                    ok = data.get("success", False)
                    extra = data.get("additionalProp1", {})
                    suffix = f" (id={extra.get('id')}, dim={extra.get('dim')})" if isinstance(extra, dict) else ""
                    dispatcher.utter_message(text=f"{'✅' if ok else '⚠️'} {msg}{suffix}")
        return []

class ActionCreatePropertyEmbedding(Action):
    def name(self) -> Text:
        return "action_create_property_embedding"

    async def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        txt = tracker.latest_message.get("text") or ""
        payload = None
        try:
            start = txt.find("{"); end = txt.rfind("}")
            if start != -1 and end != -1 and end > start:
                payload = json.loads(txt[start:end+1])
        except Exception:
            payload = None

        if not payload:
            dispatcher.utter_message(text="I couldn't find a valid JSON payload. Please paste the property JSON.")
            return []

        url = f"{API_BASE}/api/v2/property/embedding"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                if resp.status >= 400:
                    text = await resp.text()
                    dispatcher.utter_message(text=f"Created failed: {resp.status} {text}")
                else:
                    data = await resp.json()
                    # New shape: { message, unitId, success, additionalProp1? }
                    msg = data.get("message") or "Embedding created."
                    ok = data.get("success", False)
                    extra = data.get("additionalProp1", {})
                    suffix = f" (id={extra.get('id')}, dim={extra.get('dim')})" if isinstance(extra, dict) else ""
                    dispatcher.utter_message(text=f"{'✅' if ok else '⚠️'} {msg}{suffix}")
        return []

    class ActionDeletePropertyEmbedding(Action):
        def name(self) -> Text:
            return "action_delete_property_embedding"

        async def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
            txt = tracker.latest_message.get("text") or ""
            payload = None
            try:
                start = txt.find("{"); end = txt.rfind("}")
                if start != -1 and end != -1 and end > start:
                    payload = json.loads(txt[start:end+1])
            except Exception:
                payload = None

            if not payload or "id" not in payload:
                dispatcher.utter_message(text="I couldn't find a valid JSON payload with an 'id' field. Please paste the property JSON.")
                return []
    
            prop_id = payload["id"]
            url = f"{API_BASE}/api/v2/property/embedding/{prop_id}"
            async with aiohttp.ClientSession() as session:
                async with session.delete(url) as resp:
                    if resp.status >= 400:
                        text = await resp.text()
                        dispatcher.utter_message(text=f"Delete failed: {resp.status} {text}")
                    else:
                        data = await resp.json()
                        msg = data.get("message") or "Embedding deleted."
                        ok = data.get("success", False)
                        dispatcher.utter_message(text=f"{'✅' if ok else '⚠️'} {msg}")
            return []