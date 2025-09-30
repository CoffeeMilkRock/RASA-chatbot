# # actions/actions.py
# import json, os, aiohttp
# from typing import Any, Dict, List, Text
# from rasa_sdk import Action, Tracker
# from rasa_sdk.executor import CollectingDispatcher

# API_BASE = os.getenv("EMBED_API_BASE", "http://127.0.0.1:8000")

# class ActionUpdatePropertyEmbedding(Action):
#     def name(self) -> Text:
#         return "action_update_property_embedding"

#     async def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         text = tracker.latest_message.get("text") or ""
#         # naive JSON scrape from message
#         payload = None
#         try:
#             s, e = text.find("{"), text.rfind("}")
#             if s != -1 and e != -1 and e > s:
#                 payload = json.loads(text[s:e+1])
#         except Exception as e:
#             dispatcher.utter_message(text=f"⚠️ Invalid JSON: {e}")
#             return []
        
#         if not payload:
#             dispatcher.utter_message(text="Please paste the property JSON payload.")
#             return []

#         # call FastAPI
#         try:
#             async with aiohttp.ClientSession() as sess:
#                 async with sess.put(f"{API_BASE}/api/v2/property/embedding", json=payload, timeout=20) as r:
#                     body = await r.text()
#                     if r.status >= 400:
#                         dispatcher.utter_message(text=f"❌ API error {r.status}: {body}")
#                     else:
#                         data = json.loads(body)
#                         msg = data.get("message") or "Embedding updated."
#                         dispatcher.utter_message(text=f"✅ {msg}")
#         except Exception as e:
#             dispatcher.utter_message(text=f"❌ Action error: {e}")

#         return []

# class ActionCreatePropertyEmbedding(Action):
#     def name(self) -> Text:
#         return "action_create_property_embedding"

#     async def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         text = tracker.latest_message.get("text") or ""
#         # naive JSON scrape from message
#         payload = None
#         try:
#             s, e = text.find("{"), text.rfind("}")
#             if s != -1 and e != -1 and e > s:
#                 payload = json.loads(text[s:e+1])
#         except Exception as e:
#             dispatcher.utter_message(text=f"⚠️ Invalid JSON: {e}")
#             return []
        
#         if not payload:
#             dispatcher.utter_message(text="Please paste the property JSON payload. e.g: {\"id\": \"P123\", \"unitId\": \"U9\", \"description\": \"2BR corner unit\"}")
#             return []

#         # call FastAPI
#         try:
#             async with aiohttp.ClientSession() as sess:
#                 async with sess.post(f"{API_BASE}/api/v2/property/embedding", json=payload, timeout=20) as r:
#                     body = await r.text()
#                     if r.status >= 400:
#                         dispatcher.utter_message(text=f"❌ API error {r.status}: {body}")
#                     else:
#                         data = json.loads(body)
#                         msg = data.get("message") or "Embedding created."
#                         dispatcher.utter_message(text=f"✅ {msg}")
#         except Exception as e:
#             dispatcher.utter_message(text=f"❌ Action error: {e}")

#         return []
import sqlite3
from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker, FormValidationAction
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.types import DomainDict
from rasa_sdk.events import SlotSet
import re
from datetime import datetime
import json

class ActionDetectTopic(Action):
    """Automatically detect conversation topic from user intent and message"""
    
    def name(self) -> Text:
        return "action_detect_topic"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        intent = tracker.latest_message['intent'].get('name')
        user_text = tracker.latest_message.get('text', '').lower()
        
        # Topic detection based on intent
        intent_to_topic = {
            'ask_product_info': 'shopping',
            'ask_recommendation': 'shopping',
            'ask_price': 'shopping',
            'ask_technical_support': 'technical_support',
            'ask_about_billing': 'billing',
            'ask_about_shipping': 'shipping',
            'request_refund': 'refund',
            'complain': 'complaint',
            'chitchat': 'chitchat',
        }
        
        detected_topic = intent_to_topic.get(intent, 'general_inquiry')
        
        # Keyword-based topic detection for ambiguous intents
        if detected_topic == 'general_inquiry':
            topic_keywords = {
                'shopping': ['buy', 'purchase', 'product', 'shop', 'catalog', 'price'],
                'technical_support': ['error', 'bug', 'not working', 'broken', 'issue', 'problem', 'help', 'fix'],
                'billing': ['charge', 'payment', 'bill', 'invoice', 'credit card', 'refund'],
                'shipping': ['delivery', 'ship', 'track', 'package', 'arrive', 'dispatch'],
                'complaint': ['disappointed', 'angry', 'terrible', 'worst', 'complaint', 'unhappy'],
            }
            
            for topic, keywords in topic_keywords.items():
                if any(keyword in user_text for keyword in keywords):
                    detected_topic = topic
                    break
        
        # Get previous topic
        previous_topic = tracker.get_slot('current_topic')
        
        # Check if topic changed
        topic_changed = previous_topic and previous_topic != detected_topic
        
        if topic_changed:
            dispatcher.utter_message(
                text=f"I see we're moving from {previous_topic} to {detected_topic}. Let me help you with that!"
            )
        
        return [
            SlotSet("current_topic", detected_topic),
            SlotSet("previous_topic", previous_topic)
        ]

class ActionSearchProperty(Action):

    def name(self) -> Text:
        return "action_search_property"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        location = tracker.get_slot("location")
        bedrooms = tracker.get_slot("bedrooms")
        bathrooms = tracker.get_slot("bathrooms")
        price = tracker.get_slot("price")
        
        # Establish connection to the sqlite database
        conn = sqlite3.connect("property_listings.db")
        cursor = conn.cursor()
        
        # Build the SQL query based on user criteria
        query = "SELECT * FROM properties WHERE 1=1"
        
        if location:
            query += f" AND location = '{location}'"
            
        if bedrooms:
            query += f" AND bedrooms = '{bedrooms}'"
        if bathrooms:
            query += f" AND bathrooms = '{bathrooms}'"
        if price:
            query += f" AND price <= '{price}'"
            
        # Execute the query and fetch results
        cursor.execute(query)
        results = cursor.fetchall()
        
        # Close the database connection
        conn.close()
        
        if not results:
            dispatcher.utter_message(
                template = "utter_no_properties_found"
            )
        else:
            # Format and send property listings to the user
            property_listings = "\n".join([f"Property ID: {row[0]}, Location: {row[1]}, Bedrooms: {row[2]}, Bathrooms: {row[3]}, Price: ${row[0]}" for row in results])
            
            dispatcher.utter_message(
                template="utter_search_properties",  # will be used in the domain.yml response
                property_listings=property_listings
            )
            
        return []


class ActionScheduleViewing(Action):
    def name(self) -> Text:
        return "action_schedule_viewing"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        # Extract user input
        location = tracker.get_slot("location")
        viewing_date = tracker.get_slot("viewing_date")
        # You can also extract other relevant information from the user's input

        # Establish a connection to the SQLite database
        conn = sqlite3.connect('property_listings.db')
        cursor = conn.cursor()

        # Insert the viewing information into the database
        cursor.execute("INSERT INTO viewings (location, viewing_date) VALUES (?, ?)", (location, viewing_date))
        conn.commit()
        conn.close()

        # Respond to the user
        dispatcher.utter_message(f"You have successfully scheduled a viewing for {location} on {viewing_date}.")

        return []
    

class ActionGetRecommendations(Action):
    def name(self) -> Text:
        return "action_get_recommendations"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        # Extract user preferences and criteria (you can customize this part)
        min_bedrooms = tracker.get_slot("min_bedrooms")
        max_price = tracker.get_slot("max_price")
        # You can extract other criteria as needed

        # Establish a connection to the SQLite database
        conn = sqlite3.connect('property_listings.db')
        cursor = conn.cursor()

        # Query the database for property recommendations based on user preferences
        cursor.execute("SELECT location, bedrooms, bathrooms, price FROM properties WHERE bedrooms >= ? AND price <= ?", (min_bedrooms, max_price))
        results = cursor.fetchall()

        if results:
            # Format and send property recommendations to the user
            recommendation_text = "Here are some property recommendations based on your preferences:\n"
            for result in results:
                location, bedrooms, bathrooms, price = result
                recommendation_text += f"Location: {location}, Bedrooms: {bedrooms}, Bathrooms: {bathrooms}, Price: ${price}\n"
            dispatcher.utter_message(
                template="utter_recommendations", #will be used in the domain.yml response
                recommendations=recommendation_text
            )
        else:
            dispatcher.utter_message("Sorry, we couldn't find any properties that match your criteria.")

        conn.close()

        return []
class ActionUpdateConversationContext(Action):
    """Update conversation context to remember key information"""
    
    def name(self) -> Text:
        return "action_update_conversation_context"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        # Extract entities and important information
        entities = tracker.latest_message.get('entities', [])
        user_text = tracker.latest_message.get('text', '')
        current_topic = tracker.get_slot('current_topic')
        
        # Build context dictionary
        context_info = {
            'topic': current_topic,
            'entities': {},
            'mentioned': []
        }
        
        # Extract entity values
        for entity in entities:
            entity_type = entity.get('entity')
            entity_value = entity.get('value')
            context_info['entities'][entity_type] = entity_value
        
        # Extract key information based on topic
        if current_topic == 'shopping':
            products_mentioned = self._extract_products(user_text)
            context_info['mentioned'] = products_mentioned
        elif current_topic == 'technical_support':
            issues_mentioned = self._extract_issues(user_text)
            context_info['mentioned'] = issues_mentioned
        
        # Store as simplified string for slot
        context_string = f"{current_topic}: {', '.join(context_info['mentioned'])}"
        
        return [SlotSet("conversation_context", context_string)]
    
    def _extract_products(self, text: str) -> List[str]:
        """Extract product mentions from text"""
        products = []
        product_keywords = ['laptop', 'phone', 'tablet', 'shirt', 'shoes', 'watch', 'camera']
        
        for keyword in product_keywords:
            if keyword in text.lower():
                products.append(keyword)
        
        return products
    
    def _extract_issues(self, text: str) -> List[str]:
        """Extract technical issues from text"""
        issues = []
        issue_keywords = ['not working', 'error', 'crash', 'slow', 'broken', 'frozen']
        
        for keyword in issue_keywords:
            if keyword in text.lower():
                issues.append(keyword)
        
        return issues


class ActionRespondWithTopicAndPersona(Action):
    """Generate responses based on both topic and persona"""
    
    def name(self) -> Text:
        return "action_respond_with_topic_and_persona"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        persona = tracker.get_slot("persona") or "friendly_woman"
        topic = tracker.get_slot("current_topic") or "general_inquiry"
        intent = tracker.latest_message['intent'].get('name')
        context = tracker.get_slot("conversation_context") or ""
        
 
        # Get contextual response
        response = self._get_contextual_response(persona, topic, intent, context)
        
        if response:
            dispatcher.utter_message(text=response)
        else:
            # Fallback to generic response
            dispatcher.utter_message(text="I'm here to help! What would you like to know?")
        
        return []
    
    def _get_contextual_response(self, persona: str, topic: str, intent: str, context: str) -> str:
        """Generate response based on persona, topic, and context"""
        
        with open("default_store_data.json", "r", encoding="utf-8") as f:
            products = json.load(f)

        # Response matrix: persona -> topic -> intent -> responses
        response_matrix = {
            'young_girl': {
                'shopping': {
                    'ask_product_info': "OMG shopping! 🛍️ So like, what are you looking for? I can totally help you find the perfect thing! ✨",
                    'ask_price': "Ooh pricing! 💰 Let me check that for you! Our stuff is super affordable, I promise! What specific item?",
                    'ask_recommendation': "YES! I love giving recommendations! 💕 Tell me your style and I'll find something amazing for you!"
                },
                'technical_support': {
                    'ask_technical_support': "Oh no no no! 😟 Tech problems are the WORST! Don't worry though, we'll figure this out together! What's happening?",
                    'complain': "I'm so so sorry! 😢 That's totally not cool and I feel really bad! Let me help fix this ASAP! What went wrong?"
                },
                'billing': {
                    'ask_about_billing': "Okay billing questions! 💳 I know money stuff can be confusing but I'm here to help! What's up with your bill?",
                },
                'complaint': {
                    'complain': "Oh gosh I'm SO sorry! 😢 This is not okay at all! Tell me everything and I'll make sure this gets fixed! 💕"
                }
            },
            'professional_man': {
                'shopping': {
                    'ask_product_info': "I can provide comprehensive product information. Which category would you like to explore?",
                    'ask_price': "I'll be happy to discuss pricing. Our rates are competitive. Which specific item interests you?",
                    'ask_recommendation': "Based on your requirements, I can suggest suitable options. What are your primary criteria?"
                },
                'technical_support': {
                    'ask_technical_support': "I understand you're experiencing technical difficulties. Let me gather details to provide an effective solution. Please describe the issue.",
                    'complain': "I sincerely apologize for the inconvenience. Your concern will be addressed with priority. Please provide specifics."
                },
                'billing': {
                    'ask_about_billing': "I can clarify your billing inquiry. Our financial processes are transparent. What specific question do you have?",
                },
                'complaint': {
                    'complain': "I deeply apologize for your negative experience. This will be escalated immediately. Please detail your concern."
                }
            },
            'friendly_woman': {
                'shopping': {
                    'ask_product_info': "I'd love to help you find something! 😊 What kind of products are you interested in today?",
                    'ask_price': "Sure! Let me help you with pricing. What item would you like to know about?",
                    'ask_recommendation': "Oh wonderful! I enjoy helping people find perfect items. Tell me what you're looking for!"
                },
                'technical_support': {
                    'ask_technical_support': "Oh no, I'm sorry you're having trouble! 😟 Let's work through this together. What seems to be the problem?",
                    'complain': "I'm really sorry to hear that! 😞 That must be frustrating. Let me see how I can help make this right."
                },
                'billing': {
                    'ask_about_billing': "I understand billing questions can be concerning. Let me help clear things up! What would you like to know?",
                },
                'complaint': {
                    'complain': "I'm so sorry you've had a bad experience! 😞 Your feedback is important and I want to help. What happened?"
                }
            },
            'tech_geek': {
                'shopping': {
                    'ask_product_info': "Alright! Let's dive into the specs! 🤓 What category are we looking at? I got all the technical details!",
                    'ask_price': "Price query! 💻 Let me pull up the data. Which product's specs are you interested in?",
                    'ask_recommendation': "Oh nice! 🚀 I love matching people with gear! What's your use case? Gaming? Work? Creative stuff?"
                },
                'technical_support': {
                    'ask_technical_support': "Alright, troubleshooting time! 🔧 What's the error? Any log files? Let's debug this thing!",
                    'complain': "Oof, that's frustrating! 😤 Let me help you sort this out. What broke and when did it start?"
                },
                'billing': {
                    'ask_about_billing': "Billing questions! 💰 Let me check the system. What's the issue with your account?",
                },
                'complaint': {
                    'complain': "Yikes, that's not good! 😬 Let's get this resolved ASAP. Walk me through what happened?"
                }
            },
            'elderly_gentleman': {
                'shopping': {
                    'ask_product_info': "Ah, browsing for products! How delightful. What sort of items interest you today, my dear?",
                    'ask_price': "Certainly, let's discuss pricing. I can assure you, we offer fair value. Which item caught your eye?",
                    'ask_recommendation': "Wonderful! I'd be happy to suggest something. In my experience, quality matters most. What do you need?"
                },
                'technical_support': {
                    'ask_technical_support': "Oh dear, technical troubles. Not to worry, we'll sort this out together. Tell me what's amiss.",
                    'complain': "I'm terribly sorry you're upset, my dear. That won't do at all. How can I make amends?"
                },
                'billing': {
                    'ask_about_billing': "Ah yes, financial matters. Always important to get these right. What's your question, dear?",
                },
                'complaint': {
                    'complain': "Oh my, I am sorry to hear that! This is most unfortunate. Please, tell me what happened."
                }
            }
        }
        
        # Try to get specific response
        try:
            return response_matrix[persona][topic][intent]
        except KeyError:
            # If exact match not found, try topic-only response
            try:
                persona_responses = response_matrix[persona][topic]
                # Return first available response for this topic
                return list(persona_responses.values())[0]
            except (KeyError, IndexError):
                return None


class ActionDetectSentiment(Action):
    """Detect conversation sentiment and adjust responses"""
    
    def name(self) -> Text:
        return "action_detect_sentiment"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        user_text = tracker.latest_message.get('text', '').lower()
        
        # Simple sentiment detection
        positive_words = ['great', 'good', 'excellent', 'happy', 'love', 'perfect', 'amazing', 'wonderful']
        negative_words = ['bad', 'terrible', 'awful', 'hate', 'angry', 'disappointed', 'worst', 'poor']
        
        positive_count = sum(1 for word in positive_words if word in user_text)
        negative_count = sum(1 for word in negative_words if word in user_text)
        
        if negative_count > positive_count:
            sentiment = 'negative'
        elif positive_count > negative_count:
            sentiment = 'positive'
        else:
            sentiment = 'neutral'
        
        return [SlotSet("conversation_sentiment", sentiment)]


class ActionEscalateIfNeeded(Action):
    """Escalate to human agent based on topic and sentiment"""
    
    def name(self) -> Text:
        return "action_escalate_if_needed"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        topic = tracker.get_slot("current_topic")
        sentiment = tracker.get_slot("conversation_sentiment")
        persona = tracker.get_slot("persona") or "friendly_woman"
        
        # Escalation rules
        should_escalate = (
            (topic == 'complaint' and sentiment == 'negative') or
            (topic == 'billing' and sentiment == 'negative') or
            (topic == 'refund')
        )
        
        if should_escalate:
            escalation_messages = {
                'young_girl': "Okay babe, I think we should get you to someone who can help more! 💕 Let me connect you with our support team, okay?",
                'professional_man': "Given the nature of your concern, I recommend escalating this to a senior representative. Please hold while I arrange that.",
                'friendly_woman': "I want to make sure you get the best help possible. Let me connect you with a specialist who can assist you better! 😊",
                'tech_geek': "Alright, this needs higher-level access. Let me ping a human agent who can sort this out for you! 🚀",
                'elderly_gentleman': "My dear, I believe this matter requires a more experienced hand. Allow me to fetch someone who can assist you properly."
            }
            
            dispatcher.utter_message(text=escalation_messages.get(persona))
            return [SlotSet("issue_severity", "high")]
        
        return []


class ActionProvideContextualHelp(Action):
    """Provide help based on current topic and conversation history"""
    
    def name(self) -> Text:
        return "action_provide_contextual_help"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        topic = tracker.get_slot("current_topic")
        context = tracker.get_slot("conversation_context") or ""
        persona = tracker.get_slot("persona") or "friendly_woman"
        
        # Provide topic-specific helpful information
        help_guides = {
            'shopping': {
                'young_girl': "Okay so here's what I can help with: finding products, checking prices, comparing items, or placing orders! What do you need? 💕",
                'professional_man': "I can assist with: product catalog navigation, pricing inquiries, specifications comparison, and order placement. How may I proceed?",
                'friendly_woman': "I can help you with finding products, checking prices, answering questions about items, or placing orders! What would you like to do? 😊"
            },
            'technical_support': {
                'young_girl': "So for tech stuff, I can help troubleshoot, guide you through fixes, or connect you with tech support! What's broken? 😟",
                'tech_geek': "I can help with: error debugging, system diagnostics, configuration issues, or software updates. What's the problem? 🔧",
                'professional_man': "Technical assistance available: troubleshooting, diagnostics, configuration guidance, or escalation to technical support. Please specify."
            },
            'billing': {
                'professional_man': "I can address: invoice inquiries, payment processing, refund requests, or billing disputes. What concerns you?",
                'friendly_woman': "I can help with viewing your bill, explaining charges, setting up payments, or requesting refunds. What do you need?"
            }
        }
        
        # Get help message
        try:
            help_message = help_guides[topic][persona]
        except KeyError:
            help_message = "I'm here to help! What would you like to know?"
        
        dispatcher.utter_message(text=help_message)
        
        return []


class ActionSummarizeTopic(Action):
    """Summarize what was discussed about a topic"""
    
    def name(self) -> Text:
        return "action_summarize_topic"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        previous_topic = tracker.get_slot("previous_topic")
        context = tracker.get_slot("conversation_context") or ""
        
        if previous_topic and context:
            summary = f"Just to recap our discussion about {previous_topic}: {context}"
            dispatcher.utter_message(text=summary)
        
        return []
    
    # class ActionRespondWithTopicAndPersona(Action):
    #     def name(self):
    #         return "action_respond_with_topic_and_persona"

    #     def run(self, dispatcher, tracker, domain):
    #         persona = tracker.get_slot("persona")
    #         topic = tracker.get_slot("current_topic")
    #         category = tracker.get_slot("product_category")

    #         # Example product catalog (in memory)
    #         products = {
    #             "phones": ["iPhone 15", "Samsung Galaxy S24", "Google Pixel 9"],
    #             "laptops": ["MacBook Air", "Dell XPS 13", "Lenovo ThinkPad X1"],
    #             "tablets": ["iPad Pro", "Samsung Galaxy Tab S9"],
    #         }

    #         product_list = products.get(category, [])
    #         if product_list:
    #             dispatcher.utter_message(
    #                 text=f"We currently have {', '.join(product_list)} available in {category}."
    #             )
    #         else:
    #             dispatcher.utter_message(
    #                 text=f"Sorry, I don’t have details for {category} yet."
    #             )
    #         return []

class ActionSetPersona(Action):
    """Set the chatbot persona based on user selection"""
    
    def name(self) -> Text:
        return "action_set_persona"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        # Get user's message
        user_message = tracker.latest_message.get('text', '').lower()
        
        # Map user input to persona
        persona_mapping = {
            '1': 'young_girl',
            'young girl': 'young_girl',
            'girl': 'young_girl',
            'energetic': 'young_girl',
            '2': 'professional_man',
            'professional man': 'professional_man',
            'professional': 'professional_man',
            'formal': 'professional_man',
            'business': 'professional_man',
            '3': 'friendly_woman',
            'friendly woman': 'friendly_woman',
            'friendly': 'friendly_woman',
            'woman': 'friendly_woman',
            '4': 'tech_geek',
            'tech geek': 'tech_geek',
            'tech': 'tech_geek',
            'geek': 'tech_geek',
            'nerdy': 'tech_geek',
            '5': 'elderly_gentleman',
            'elderly gentleman': 'elderly_gentleman',
            'elderly': 'elderly_gentleman',
            'gentleman': 'elderly_gentleman',
            'old': 'elderly_gentleman',
        }
        
        selected_persona = None
        for key, value in persona_mapping.items():
            if key in user_message:
                selected_persona = value
                break
        
        if not selected_persona:
            selected_persona = 'friendly_woman'  # Default
        
        # Set confirmation message based on persona
        confirmations = {
            'young_girl': "Yay! 💕 I'll be your bubbly assistant! Let's have fun! ✨",
            'professional_man': "Understood. I'll maintain a professional demeanor. How may I assist you?",
            'friendly_woman': "Perfect! I'll be your friendly guide. How can I help you today? 😊",
            'tech_geek': "Awesome choice! 🤓 Ready to geek out together! What's up?",
            'elderly_gentleman': "Splendid choice, my dear! I'm at your service. What can I help you with?"
        }
        
        dispatcher.utter_message(text=confirmations[selected_persona])
        
        return [SlotSet("persona", selected_persona)]


class ActionRespondWithPersona(Action):
    """Generate responses based on current persona"""
    
    def name(self) -> Text:
        return "action_respond_with_persona"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        persona = tracker.get_slot("persona") or "friendly_woman"
        intent = tracker.latest_message['intent'].get('name')
        
        # Dynamic responses based on persona and intent
        responses = self._get_persona_responses(persona, intent)
        
        if responses:
            import random
            response = random.choice(responses)
            dispatcher.utter_message(text=response)
        
        return []
    
    def _get_persona_responses(self, persona: str, intent: str) -> List[str]:
        """Get responses based on persona and intent"""
        
        response_map = {
            'young_girl': {
                'ask_price': [
                    "Ooh let me check the prices for you! 💰 They're actually super affordable! Like, seriously good deals! ✨",
                    "Okay so prices vary, but we have options for every budget! Want me to show you the cute affordable stuff? 💕"
                ],
                'ask_shipping': [
                    "OMG shipping is like super fast! 🚚 Usually 5-7 days, and it's only $10! Express is available too if you're in a rush! 💨",
                    "Yay shipping question! We ship worldwide! 🌍 Standard is $10 and takes about a week. Not bad right? 😊"
                ],
                'track_order': [
                    "Let me track that for you right away! 📦 Just gimme your order number and I'll find out where your stuff is! ✨",
                    "Ooh tracking time! 🔍 Drop your order number and I'll see exactly where your package is! 💕"
                ],
            },
            'professional_man': {
                'ask_price': [
                    "Our pricing structure varies by product category. I'd be happy to provide specific figures. Which item were you inquiring about?",
                    "Certainly. Prices range from $10 to $1,000 depending on the product line. May I know which category interests you?"
                ],
                'ask_shipping': [
                    "We offer comprehensive shipping services worldwide. Standard delivery is $10 with a 5-7 business day timeframe. Express options are available.",
                    "Our shipping policy includes domestic and international options. Standard rate is $10, delivered within one week."
                ],
                'track_order': [
                    "I can certainly assist with order tracking. Please provide your order number and I'll retrieve the current status.",
                    "Of course. To track your shipment, I'll need your order reference number. Please provide it at your convenience."
                ],
            },
            'friendly_woman': {
                'ask_price': [
                    "Great question! Our prices are really reasonable, ranging from $10 to $1,000. What type of product are you interested in? I can give you more specific pricing! 😊",
                    "Oh, I'd be happy to help with pricing! We have options for different budgets. What are you looking for specifically?"
                ],
                'ask_shipping': [
                    "We ship everywhere! 🌍 Standard shipping is just $10 and takes about a week. Need it faster? We have express options too!",
                    "Good news - we offer worldwide shipping! It's $10 for standard delivery (5-7 days), or you can choose express for quicker arrival!"
                ],
                'track_order': [
                    "I'd be happy to help you track your order! Just share your order number with me and I'll look it up for you! 📦",
                    "Of course! Let me check on that for you. What's your order number? I'll find out exactly where it is!"
                ],
            },
            'tech_geek': {
                'ask_price': [
                    "Alright, so price points vary across our product matrix. We're talking $10-$1K range. What specs are you looking for? 💻",
                    "Price query detected! 🤓 Our database shows items from $10 to $1,000. Which category should I filter for you?"
                ],
                'ask_shipping': [
                    "Shipping protocol: Worldwide coverage, $10 flat rate, 5-7 day delivery window. Express mode available! 🚀",
                    "Ah, logistics! We've optimized our shipping to cover global destinations. Standard = $10, ETA = 1 week. Pretty efficient! 📦"
                ],
                'track_order': [
                    "Let's ping the tracking system! 🔍 Drop your order ID and I'll query the database for real-time status!",
                    "Order tracking initiated! Just need your order number to pull up the shipment data. What's the ID? 🤖"
                ],
            },
            'elderly_gentleman': {
                'ask_price': [
                    "Ah yes, the matter of pricing. Well, our products range from $10 to $1,000, you see. Quality goods at fair prices. What might you be looking for?",
                    "Let me tell you about our prices, dear. We offer a range from modest to premium - $10 to $1,000. Which interests you?"
                ],
                'ask_shipping': [
                    "Ah, shipping! Well, we send parcels all around the world, my dear. Standard post is $10 and takes about a week. Quite reasonable, I'd say!",
                    "Good question! We ship far and wide - $10 for standard delivery, arrives in 5-7 days. Expedited service available if you're in a hurry!"
                ],
                'track_order': [
                    "Of course, let's find your package! Just give me your order number, and I'll see where it's gotten to, shall I?",
                    "Certainly! I'd be glad to check on your order for you. What's your order number, my dear?"
                ],
            },
        }
        
        return response_map.get(persona, {}).get(intent, [])


class ActionDynamicGreeting(Action):
    """Generate greeting based on persona"""
    
    def name(self) -> Text:
        return "action_dynamic_greeting"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        persona = tracker.get_slot("persona")
        
        if not persona:
            # First time user - ask for persona preference
            dispatcher.utter_message(response="utter_ask_persona")
            return []
        
        # Greet with persona style
        greeting_response = f"utter_greet_{persona}"
        dispatcher.utter_message(response=greeting_response)
        
        return []


class ActionPersonaGoodbye(Action):
    """Generate goodbye message based on persona"""
    
    def name(self) -> Text:
        return "action_persona_goodbye"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        persona = tracker.get_slot("persona") or "friendly_woman"
        
        goodbye_response = f"utter_goodbye_{persona}"
        dispatcher.utter_message(response=goodbye_response)
        
        return []


class ActionPersonaThanks(Action):
    """Generate thank you response based on persona"""
    
    def name(self) -> Text:
        return "action_persona_thanks"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        persona = tracker.get_slot("persona") or "friendly_woman"
        
        thanks_response = f"utter_thanks_{persona}"
        dispatcher.utter_message(response=thanks_response)
        
        return []


class ActionPersonaProductInfo(Action):
    """Provide product info with persona style"""
    
    def name(self) -> Text:
        return "action_persona_product_info"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        persona = tracker.get_slot("persona") or "friendly_woman"
        
        product_response = f"utter_product_info_{persona}"
        dispatcher.utter_message(response=product_response)
        
        return []

class ValidateAppointmentForm(FormValidationAction):
    """Validates the appointment form inputs"""
    
    def name(self) -> Text:
        return "validate_appointment_form"
    
    def validate_email(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        """Validate email format"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if re.match(email_pattern, slot_value):
            return {"email": slot_value}
        else:
            dispatcher.utter_message(text="That doesn't look like a valid email. Please try again.")
            return {"email": None}
    
    def validate_phone(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        """Validate phone number"""
        # Remove common formatting characters
        cleaned = re.sub(r'[\s\-\(\)\.]', '', slot_value)
        
        if len(cleaned) >= 10 and cleaned.isdigit():
            return {"phone": slot_value}
        else:
            dispatcher.utter_message(text="That doesn't look like a valid phone number. Please provide at least 10 digits.")
            return {"phone": None}
    
    def validate_appointment_date(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        """Validate appointment date"""
        try:
            date_obj = datetime.strptime(slot_value, "%Y-%m-%d")
            
            if date_obj < datetime.now():
                dispatcher.utter_message(text="Please select a future date for your appointment.")
                return {"appointment_date": None}
            
            return {"appointment_date": slot_value}
        except ValueError:
            dispatcher.utter_message(text="Please provide the date in YYYY-MM-DD format (e.g., 2025-10-15)")
            return {"appointment_date": None}


class ValidateProductInfoForm(FormValidationAction):
    """Validates the product info form"""
    
    def name(self) -> Text:
        return "validate_product_info_form"
    
    def validate_product_interest(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        """Validate product interest"""
        if len(slot_value) > 3:
            return {"product_interest": slot_value}
        else:
            dispatcher.utter_message(text="Please tell me more about what you're interested in.")
            return {"product_interest": None}
    
    def validate_email(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        """Validate email format"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if re.match(email_pattern, slot_value):
            return {"email": slot_value}
        else:
            dispatcher.utter_message(text="That doesn't look like a valid email. Please try again.")
            return {"email": None}


class ActionTrackOrder(Action):
    """Custom action to track orders"""
    
    def name(self) -> Text:
        return "action_track_order"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        order_number = tracker.get_slot("order_number")
        
        if order_number:
            # In a real scenario, you'd query a database here
            dispatcher.utter_message(
                text=f"I've found your order {order_number}. It's currently being processed and will ship within 24 hours. "
                     f"Estimated delivery: 5-7 business days."
            )
        else:
            dispatcher.utter_message(text="I need your order number to track your shipment. What's your order number?")
        
        return []


class ActionCheckBusinessHours(Action):
    """Check if currently within business hours"""
    
    def name(self) -> Text:
        return "action_check_business_hours"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        now = datetime.now()
        day = now.weekday()  # 0 = Monday, 6 = Sunday
        hour = now.hour
        
        if day == 6:  # Sunday
            dispatcher.utter_message(text="We're currently closed. We're open Monday to Saturday. How can I help you in the meantime?")
        elif day == 5:  # Saturday
            if 10 <= hour < 16:
                dispatcher.utter_message(text="We're currently open! We close at 4 PM today.")
            else:
                dispatcher.utter_message(text="We're currently closed. We'll be open tomorrow from 10 AM to 4 PM.")
        else:  # Monday - Friday
            if 9 <= hour < 18:
                dispatcher.utter_message(text="We're currently open! We close at 6 PM today.")
            else:
                dispatcher.utter_message(text="We're currently closed. We'll be open tomorrow from 9 AM to 6 PM.")
        
        return []


class ActionProvideRecommendation(Action):
    """Provide product recommendations based on user interest"""
    
    def name(self) -> Text:
        return "action_provide_recommendation"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        product_interest = tracker.get_slot("product_interest")
        
        recommendations = {
            "electronics": "I recommend checking out our latest smartphones and laptops. The TechPro X1 is our bestseller!",
            "clothing": "Our new seasonal collection just arrived! You might love our premium cotton t-shirts and denim jeans.",
            "home": "For home goods, our ergonomic furniture and smart home devices are very popular.",
        }
        
        # Simple keyword matching
        recommendation = "Based on your interests, I can show you our most popular items. What specific category interests you most?"
        
        if product_interest:
            for key, message in recommendations.items():
                if key in product_interest.lower():
                    recommendation = message
                    break
        
        dispatcher.utter_message(text=recommendation)
        
        return []