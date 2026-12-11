"""
Maelezo ya kurasa za huduma za wageni.

Maelezo halisi yanakaa kwenye database (fields za `DetailPage`: tagline, story, highlights...)
na mteja anayahariri kwenye portal. `STORIES` hapa ni maudhui ya MWANZO tu: yanajaza fields
hizo kupitia `seed_demo` na migration ya catalog 0003 (usiifute bila kubadilisha hizo mbili).
Maneno ni ya Kiingereza (UI ya mgeni). Hakuna bei wala ahadi za mwisho: kila kitu
kinathibitishwa kwenye WhatsApp.
"""

STORIES = {
    # ---------------------------------------------------------------- Excursions (kundi)
    "zanzibar-excursions": {
        "tagline": "Eight days of wonder, one island.",
        "story": [
            "Zanzibar rewards the curious. In a single week you can swim beside wild dolphins at dawn, "
            "walk a spice farm at noon and watch the sun sink behind a wooden dhow by evening.",
            "Every excursion here is run with local guides who grew up on these shores. They know the tides, "
            "the quiet corners and the stories behind every carved door, so your day feels personal, never packaged.",
        ],
        "highlights": [
            "Hand-picked trips, from sandbanks to rainforest",
            "Local guides who know the island by heart",
            "Pick-up from your hotel can be arranged",
            "Private or small-group options",
            "One WhatsApp message to plan several days",
        ],
        "facts": [("Trips", "8 signature days"), ("Style", "Private or shared"), ("Best for", "Couples, families, friends")],
    },
    "dolphin-adventure": {
        "tagline": "Sunrise, open water and a pod of wild dolphins.",
        "story": [
            "Kizimkazi, on Zanzibar's south coast, is one of the few places in East Africa where bottlenose and "
            "humpback dolphins live close to shore all year. The boats head out early, when the sea is glassy and "
            "the dolphins are most playful.",
            "Your skipper reads the water and keeps a respectful distance. When the moment is right you slip in "
            "with mask and fins and watch them glide beneath you. Afterwards there is time to snorkel the reef and "
            "explore the old fishing village, home to one of the oldest mosques in East Africa.",
        ],
        "highlights": [
            "Early-morning boat trip from Kizimkazi",
            "Chance to swim and snorkel near wild dolphins",
            "Coral reef snorkelling stop",
            "Respectful, guide-led wildlife viewing",
            "Easy to combine with Jozani Forest",
        ],
        "plan": [
            ("Early morning", "Pick-up from your hotel and drive south to Kizimkazi."),
            ("On the water", "Boat ride in search of the dolphin pods, with guided swim stops."),
            ("Reef time", "Snorkel the coral nearby while the boat waits."),
            ("Back on shore", "Fresh coconut, a walk through the village and return to your hotel."),
        ],
        "included": ["Return transport from your hotel", "Boat and skipper", "Mask, snorkel and fins", "Local guide", "Drinking water"],
        "bring": ["Swimwear and a towel", "Reef-safe sunscreen", "Hat and sunglasses", "Waterproof phone pouch"],
        "facts": [("Duration", "Half day"), ("Starts", "Early morning"), ("Best for", "Swimmers and nature lovers")],
        "faq": [
            ("Are dolphin sightings guaranteed?", "They are wild animals, so no one can promise it, but sightings at Kizimkazi are very common, especially in the early morning."),
            ("Do I need to be a strong swimmer?", "No. Life jackets are available and you can watch from the boat if you prefer."),
        ],
    },
    "prison-island-escape": {
        "tagline": "Giant tortoises, turquoise reef and a story of the old empire.",
        "story": [
            "A short boat ride from Stone Town, Changuu, better known as Prison Island, was built as a jail in the 1890s "
            "but never held a prisoner. It later became a quarantine station and today it is a quiet, green escape.",
            "The island is home to a sanctuary of Aldabra giant tortoises, some of them more than a century old. "
            "After meeting them up close you can snorkel the clear reef around the island or relax on its small beach "
            "before cruising back to town.",
        ],
        "highlights": [
            "Boat ride across the Stone Town harbour",
            "Meet giant Aldabra tortoises, some over 100 years old",
            "Ruins of the 19th-century prison and quarantine buildings",
            "Snorkelling on the surrounding reef",
            "Views of the Stone Town skyline from the sea",
        ],
        "plan": [
            ("Morning or afternoon", "Meet your guide on the Stone Town beach and board the boat."),
            ("Changuu Island", "Walk the tortoise sanctuary and the historic buildings with your guide."),
            ("Snorkel", "Swim on the reef or relax on the beach."),
            ("Return", "Cruise back to Stone Town, with an optional stop at a sandbank."),
        ],
        "included": ["Boat transfer", "Local guide", "Snorkelling equipment", "Drinking water"],
        "bring": ["Swimwear", "Sunscreen and hat", "Comfortable sandals", "Small cash for the island entry fee if not included"],
        "facts": [("Duration", "Half day"), ("From", "Stone Town"), ("Best for", "Families and history fans")],
        "faq": [
            ("Is it suitable for children?", "Yes, the boat ride is short and children love the tortoises."),
            ("Can I combine it with Stone Town?", "Absolutely. Many guests do Prison Island in the morning and a Stone Town walk in the afternoon."),
        ],
    },
    "safari-blue-paradise": {
        "tagline": "A full day of dhows, coral gardens and seafood on the sand.",
        "story": [
            "Safari Blue is Zanzibar's classic day at sea. Traditional wooden dhows sail from Fumba into the "
            "Menai Bay Conservation Area, a protected marine area of islands, lagoons and reefs on the south-west coast.",
            "The day unfolds slowly: snorkelling over coral gardens, swimming in a mangrove lagoon, a sandbank "
            "that appears at low tide, and a long seafood lunch on a quiet island under the shade of a baobab tree. "
            "You sail home in the late afternoon light, salty, sun-kissed and very happy.",
        ],
        "highlights": [
            "Sail on a traditional Zanzibari dhow",
            "Snorkelling in the Menai Bay Conservation Area",
            "Swim in a mangrove lagoon",
            "Seafood lunch and tropical fruit on an island",
            "Chance to spot dolphins on the way",
        ],
        "plan": [
            ("Morning", "Pick-up from your hotel and drive to Fumba village."),
            ("At sea", "Sail by dhow to the reefs and snorkel the coral gardens."),
            ("Midday", "Sandbank stop, then a seafood feast on Kwale Island."),
            ("Afternoon", "Swim in the lagoon, see the giant baobab and sail back at golden hour."),
        ],
        "included": ["Return hotel transfers", "Dhow cruise with crew", "Snorkelling gear", "Seafood lunch and fruit", "Soft drinks and water"],
        "bring": ["Swimwear and towel", "Reef-safe sunscreen", "Hat and sunglasses", "A light shirt for the boat"],
        "facts": [("Duration", "Full day"), ("From", "Fumba, south-west coast"), ("Best for", "A perfect day at sea")],
        "faq": [
            ("Is there food for vegetarians?", "Yes. Tell us on WhatsApp and we will arrange a vegetarian lunch."),
            ("What if the sea is rough?", "Trips depend on the weather. If it is unsafe, we move your day or offer an alternative."),
        ],
    },
    "spice-island-secrets": {
        "tagline": "Touch, smell and taste the spices that made Zanzibar famous.",
        "story": [
            "Long before the beaches made it famous, Zanzibar was the Spice Island. Cloves, nutmeg, cinnamon and "
            "vanilla grew here in such abundance that the island's trade reached across the Indian Ocean.",
            "On a working spice farm your guide picks leaves and seeds straight from the plants and lets you guess "
            "what they are. You will crush lemongrass, peel cinnamon bark, taste seasonal fruit and leave with "
            "a new respect for what is in your kitchen cupboard.",
        ],
        "highlights": [
            "Guided walk on a working spice farm",
            "Taste fresh tropical fruit in season",
            "Learn how cloves, vanilla and nutmeg grow",
            "Watch a climber scale a coconut palm",
            "Buy spices directly from local farmers",
        ],
        "plan": [
            ("Pick-up", "Drive from your hotel into the green heart of the island."),
            ("Farm walk", "Guided tour through the spice gardens, tasting as you go."),
            ("Fruit tasting", "Seasonal fruit served fresh on the farm."),
            ("Shopping", "Optional spice shop visit, then return to your hotel."),
        ],
        "included": ["Return transport", "Local farm guide", "Fruit tasting", "Drinking water"],
        "bring": ["Comfortable shoes", "Insect repellent", "Small cash for spices"],
        "facts": [("Duration", "Half day"), ("Where", "Central Zanzibar"), ("Best for", "Food lovers and families")],
        "faq": [
            ("Can I combine it with Stone Town?", "Yes, the spice farms are close to town and pair perfectly with a Stone Town walk."),
        ],
    },
    "stone-town-time-travel": {
        "tagline": "Carved doors, narrow alleys and a thousand years of trade.",
        "story": [
            "Stone Town is a UNESCO World Heritage Site and the soul of Zanzibar. Its maze of narrow streets blends "
            "Swahili, Arab, Persian, Indian and European influences, written into every balcony and brass-studded door.",
            "With a local guide you walk from the Old Fort to the old slave market, now a moving memorial, through "
            "busy bazaars and quiet courtyards. Stay into the evening and the Forodhani Gardens fill with the smoke "
            "and colour of the island's famous street food market.",
        ],
        "highlights": [
            "UNESCO World Heritage old town",
            "Famous carved Zanzibar doors",
            "Former slave market and memorial",
            "Darajani bazaar and spice stalls",
            "Optional evening at the Forodhani food market",
        ],
        "plan": [
            ("Meet your guide", "Start at the waterfront near the Old Fort."),
            ("The old town", "Palaces, mosques, churches and the stories behind the doors."),
            ("Memorial", "A respectful visit to the former slave market site."),
            ("The market", "Walk through Darajani bazaar, then free time or Forodhani at sunset."),
        ],
        "included": ["Licensed local guide", "Walking tour of the old town", "Drinking water"],
        "bring": ["Comfortable walking shoes", "Clothing that covers shoulders and knees", "Small cash for entry fees and snacks"],
        "facts": [("Duration", "About 3 hours"), ("Where", "Stone Town"), ("Best for", "History and photography")],
        "faq": [
            ("Is there a dress code?", "Stone Town is a conservative, mostly Muslim town. Covering shoulders and knees is respectful and appreciated."),
            ("Can we do it in the afternoon?", "Yes. An afternoon start ends perfectly with sunset at Forodhani Gardens."),
        ],
    },
    "sunset-cruise-magic": {
        "tagline": "The sky turns gold, the sails fill, the island goes quiet.",
        "story": [
            "Few things feel more Zanzibari than a sunset on a dhow. The traditional wooden boat glides out as the "
            "afternoon heat fades and the whole coastline glows in amber light.",
            "Settle in with a cold drink and something to snack on while the crew raises the sail. It is the "
            "easiest, most romantic two hours on the island and the photographs speak for themselves.",
        ],
        "highlights": [
            "Traditional dhow under sail",
            "Golden-hour views of the coastline",
            "Drinks and light snacks on board",
            "Perfect for couples and celebrations",
            "Private dhow available on request",
        ],
        "plan": [
            ("Late afternoon", "Meet the crew on the beach and board the dhow."),
            ("Sailing", "Cruise along the coast as the light softens."),
            ("Sunset", "Watch the sun dip into the Indian Ocean."),
            ("Back on shore", "Return just after dusk."),
        ],
        "included": ["Dhow cruise with crew", "Soft drinks and water", "Light snacks"],
        "bring": ["Camera", "A light jacket for the breeze"],
        "facts": [("Duration", "About 2 hours"), ("Starts", "Late afternoon"), ("Best for", "Couples and celebrations")],
        "faq": [
            ("Can we book a private dhow?", "Yes, private cruises for proposals, birthdays and honeymoons can be arranged on WhatsApp."),
        ],
    },
    "jozani-monkey-forest": {
        "tagline": "Into the island's last great forest, home of the red colobus.",
        "story": [
            "Jozani Chwaka Bay National Park protects Zanzibar's largest remaining natural forest. It is the home "
            "of the Zanzibar red colobus, a rare monkey found nowhere else on Earth.",
            "Your ranger leads you along shaded trails where the colobus feed and play just a few metres away, "
            "then out onto a wooden boardwalk through the mangroves, where crabs scuttle among the roots at low tide.",
        ],
        "highlights": [
            "See the endemic Zanzibar red colobus monkey",
            "Guided walk with a park ranger",
            "Mangrove boardwalk",
            "Shaded forest trails",
            "Easy to combine with Kizimkazi dolphins",
        ],
        "plan": [
            ("Pick-up", "Drive to Jozani Forest in the south-central island."),
            ("Forest trail", "Ranger-led walk to the colobus families."),
            ("Mangroves", "Walk the boardwalk through the mangrove swamp."),
            ("Return", "Back to your hotel, or continue to the south coast."),
        ],
        "included": ["Return transport", "Park ranger guide", "Drinking water"],
        "bring": ["Closed shoes", "Insect repellent", "Camera"],
        "facts": [("Duration", "Half day"), ("Where", "Jozani Chwaka Bay National Park"), ("Best for", "Wildlife and families")],
        "faq": [
            ("Is the walk difficult?", "No, the trails are flat and easy for all ages."),
        ],
    },
    "sandbank-heaven": {
        "tagline": "A ribbon of white sand that only appears at low tide.",
        "story": [
            "Just off Stone Town, the sea pulls back to reveal a perfect strip of powder-white sand surrounded by "
            "turquoise water. The locals call one of these sandbanks Nakupenda, which means \"I love you\" in Swahili.",
            "Spend a few hours swimming, snorkelling and lying in the shallows with nothing but sky around you. "
            "Many trips include fresh fruit or a simple seafood picnic right on the sand.",
        ],
        "highlights": [
            "Boat ride to a sandbank in the open ocean",
            "Crystal-clear water for swimming",
            "Snorkelling stop",
            "Fresh fruit or picnic on the sand",
            "Incredible photo opportunities",
        ],
        "plan": [
            ("Boarding", "Meet your boat on the beach near Stone Town."),
            ("The sandbank", "Swim, snorkel and relax on the sand."),
            ("Picnic", "Fresh fruit or a seafood picnic, depending on the trip."),
            ("Return", "Boat back before the tide comes in."),
        ],
        "included": ["Boat transfer", "Snorkelling gear", "Fruit and drinking water"],
        "bring": ["Swimwear and towel", "Plenty of sunscreen", "Hat and sunglasses"],
        "facts": [("Duration", "Half day"), ("Depends on", "The tide"), ("Best for", "Beach lovers")],
        "faq": [
            ("Is there shade?", "The sandbank is fully open. Some trips set up a small shade, but bring a hat and sunscreen."),
        ],
    },
    # ---------------------------------------------------------------- Huduma nyingine
    "safari": {
        "tagline": "Serengeti, Ngorongoro and Tarangire, 100% private.",
        "story": [
            "Tanzania's Northern Circuit is the safari people dream about: the endless plains of the Serengeti, "
            "the wildlife-filled Ngorongoro Crater and the giant elephant herds of Tarangire.",
            "Every safari is 100% private, run by our own local team, with the same parks, the same guide and the "
            "same 4x4 at every level. Only the lodge changes, so you choose the comfort that suits you: Budget, "
            "Middle or Luxury.",
        ],
        "highlights": [
            "100% private safari, no group joining",
            "Real price, no hidden costs",
            "Local team, direct operator",
            "Safari and Zanzibar in one company, with a free sunset cruise",
            "Fast answers on WhatsApp, 24/7, in English, Deutsch, Español and Italiano",
            "Flexible and honest: tell us what you wish",
        ],
        "plan": [
            ("Choose", "Pick a safari and the level of comfort you like."),
            ("Message", "Send the safari, number of people, dates and level on WhatsApp."),
            ("Confirm", "Pay a 30% deposit to confirm your safari."),
            ("Go", "The balance is due 30 days before. We take care of everything else."),
        ],
        "included": ["4x4 safari jeep", "Driver guide", "Accommodation", "All meals", "Drinking water", "Park fees"],
        "bring": ["Neutral-coloured clothing", "Binoculars and camera", "A warm layer for early mornings", "Passport for travel to Arusha"],
        "facts": [
            ("High season", "1 Jun – 31 Oct and 20 Dec – 10 Jan: full price"),
            ("Low season", "1 Mar – 31 May: 20% off"),
            ("Early bird", "Book 6+ months ahead and pay the 30% deposit: extra 5% off (high season only, not combined with the low season discount)"),
        ],
        "faq": [
            ("How do I confirm my safari?", "Pay a 30% deposit to confirm. The balance (70%) is due 30 days before the safari; if you book less than 30 days ahead, you pay 100% at booking. PayPal, Visa, Mastercard, Apple Pay and bank transfer are accepted. You get your confirmation on WhatsApp and email within 24 hours."),
            ("What if I cancel?", "60 days or more before: 90% refund (10% admin and lodge deposit kept). 30 to 59 days: 50%. 15 to 29 days: 25%. 14 days or less, or no show: no refund."),
            ("What if you cancel?", "You get a 100% refund or a free move to another date."),
            ("Are the safaris private?", "Yes. Every safari is 100% private, you never join another group."),
        ],
    },
    "mountain-climbing": {
        "tagline": "Stand on the roof of Africa.",
        "story": [
            "Mount Kilimanjaro rises 5,895 metres above the plains, the highest mountain in Africa and the tallest "
            "free-standing mountain in the world. Reaching Uhuru Peak at sunrise is a moment people remember for life.",
            "For a shorter challenge, Mount Meru near Arusha offers a beautiful three to four day climb through "
            "forest and wildlife. We work with experienced mountain teams who handle the guides, porters, food, "
            "equipment and park fees, so you can focus on the climb.",
        ],
        "highlights": [
            "Kilimanjaro, the highest peak in Africa",
            "Mount Meru for a shorter climb",
            "Experienced guides and porters",
            "Food, equipment and park fees arranged",
            "Routes matched to your fitness and time",
        ],
        "plan": [
            ("Choose a route", "We help you pick the mountain and route that fits you."),
            ("Arrive", "Travel from Zanzibar to Moshi or Arusha."),
            ("Climb", "Several days on the mountain with your team."),
            ("Summit", "Sunrise at the top, then descend and celebrate."),
        ],
        "included": ["Licensed mountain guides", "Porters and cook", "Meals on the mountain", "Park and camping fees arranged"],
        "bring": ["Good hiking boots", "Warm layers and a down jacket", "Sleeping bag (can be rented)", "Travel insurance that covers high altitude"],
        "facts": [("Duration", "4 to 8 days"), ("Height", "Kilimanjaro 5,895 m"), ("Best for", "Adventurers")],
        "faq": [
            ("Do I need climbing experience?", "No technical skills are needed, but you should be reasonably fit. Longer routes give your body more time to adjust to altitude."),
        ],
    },
    "bus-tickets": {
        "tagline": "Onward travel, sorted before you leave your room.",
        "story": [
            "Heading to the mainland after your stay? The journey usually starts with the ferry to Dar es Salaam, "
            "then a bus to Arusha, Moshi or wherever you are going next.",
            "Tell us your date and destination on WhatsApp. We book your seat with a trusted company and bring the "
            "ticket to your hotel, so there are no queues and no surprises on the day.",
        ],
        "highlights": [
            "Buses to Dar es Salaam, Arusha and Moshi",
            "Trusted bus companies only",
            "Tickets delivered to your hotel",
            "Ferry connections arranged on request",
            "Help in English on WhatsApp",
        ],
        "plan": [
            ("Message us", "Send your date, destination and number of passengers."),
            ("Confirm", "We share the options and confirm your seats."),
            ("Delivery", "Your ticket is delivered to your hotel."),
            ("Travel", "Clear directions to the ferry and bus station."),
        ],
        "included": ["Booking with a trusted operator", "Ticket delivery to your hotel", "Travel directions"],
        "bring": ["Passport or ID", "Ticket", "Snacks and water for the road"],
        "facts": [("Routes", "Dar, Arusha, Moshi"), ("Delivery", "To your hotel"), ("Best for", "Onward travellers")],
        "faq": [
            ("Can you book the ferry too?", "Yes, we can arrange the ferry from Zanzibar to Dar es Salaam together with your bus ticket."),
        ],
    },
    "culture-tourism": {
        "tagline": "The real Zanzibar, told by the people who live it.",
        "story": [
            "Beyond the beaches is an island of deep Swahili traditions, of spice, music, faith and the sea. "
            "Culture tourism puts you with local guides who share the history and daily life of Zanzibar from the inside.",
            "Combine Stone Town, the spice farms and Jozani Forest, or ask for a village visit, a Swahili cooking "
            "class or time with local craftspeople. Every experience is shaped around what you want to discover.",
        ],
        "highlights": [
            "Stone Town history with a local guide",
            "Spice farm visit and tasting",
            "Jozani Forest and its red colobus monkeys",
            "Village life and local crafts on request",
            "Swahili cooking experiences on request",
        ],
        "plan": [
            ("Tell us", "Share your interests and how much time you have."),
            ("Plan", "We design a day around culture, food and history."),
            ("Explore", "Spend the day with your local guide."),
            ("Return", "Back to your hotel with new stories to tell."),
        ],
        "included": ["Local guide", "Transport for the day", "Planning on WhatsApp"],
        "bring": ["Comfortable shoes", "Modest clothing", "Small cash for tips and souvenirs"],
        "facts": [("Duration", "Half or full day"), ("Style", "Tailor-made"), ("Best for", "Curious travellers")],
        "faq": [
            ("Can we visit a local village?", "Yes, respectful village visits can be arranged with a local guide."),
        ],
    },
    "transfers": {
        "tagline": "Someone is waiting for you the moment you arrive.",
        "story": [
            "Arriving on a new island should feel easy. Our driver meets you at Abeid Amani Karume International Airport "
            "or the Stone Town ferry port with a name sign and takes you straight to your hotel.",
            "Cars are clean and air-conditioned and the drivers know every corner of the island. Departure transfers, "
            "transfers between hotels and private day drivers are just as simple to arrange.",
        ],
        "highlights": [
            "Airport and ferry port pick-ups",
            "Driver waiting with a name sign",
            "Clean, air-conditioned vehicles",
            "Hotel-to-hotel and departure transfers",
            "Larger vehicles for families and groups",
        ],
        "plan": [
            ("Send details", "Your flight or ferry time and number of passengers."),
            ("Confirmation", "We confirm your driver on WhatsApp."),
            ("Arrival", "Your driver meets you at arrivals."),
            ("Hotel", "Straight to your hotel, relaxed."),
        ],
        "included": ["Private vehicle and driver", "Meet and greet", "Luggage help"],
        "bring": ["Your flight or ferry details", "A charged phone with WhatsApp"],
        "facts": [("Available", "Day and night"), ("From", "Airport and ferry port"), ("Best for", "Every guest")],
        "faq": [
            ("What if my flight is late?", "Share your flight number and the driver will follow your actual arrival time."),
            ("How long is the drive?", "It depends on the area. North and east coast hotels are usually around one hour from the airport."),
        ],
    },
    "place-to-eat": {
        "tagline": "Seafood on the sand, spice in every dish.",
        "story": [
            "Zanzibari food is a story of the Indian Ocean: Swahili, Arab and Indian flavours meeting the freshest "
            "seafood. Think octopus curry, grilled kingfish, pilau rice fragrant with spices and the famous "
            "\"Zanzibar pizza\" from the street stalls.",
            "Tell us what you are in the mood for, a romantic dinner, a local spot or the Forodhani night market, "
            "and we will suggest places near your hotel and help with the reservation.",
        ],
        "highlights": [
            "Local Swahili dishes and fresh seafood",
            "Romantic beachfront dinners",
            "Forodhani Gardens night market",
            "International food near your hotel",
            "Reservations handled for you",
        ],
        "plan": [
            ("Tell us", "Your taste, budget and the evening you have in mind."),
            ("Suggestions", "A short list of places that fit you."),
            ("Reserve", "We book the table and share the location."),
            ("Enjoy", "Transport can be arranged if needed."),
        ],
        "included": ["Personal recommendations", "Table reservations", "Transport on request"],
        "bring": ["An appetite", "Cash for local spots"],
        "facts": [("Style", "Local to fine dining"), ("When", "Lunch and dinner"), ("Best for", "Food lovers")],
        "faq": [
            ("Do you cater for dietary needs?", "Yes. Tell us about vegetarian, halal or allergy needs and we will suggest the right places."),
        ],
    },
    "curio-shops": {
        "tagline": "Take a piece of Zanzibar home.",
        "story": [
            "Zanzibar is full of beautiful things made by hand: colourful Tingatinga paintings, carved wooden "
            "boxes and doors, kanga and kikoi fabrics, jewellery and bags of fragrant spices.",
            "Shopping should be a pleasure, not a negotiation. Tell us what you are looking for and we can bring "
            "a selection of genuine local crafts to your hotel so you can choose in comfort.",
        ],
        "highlights": [
            "Tingatinga paintings and local art",
            "Wood carvings and Zanzibar chests",
            "Kanga and kikoi fabrics",
            "Spices, oils and soaps",
            "Samples brought to your hotel",
        ],
        "plan": [
            ("Tell us", "What you would like and your budget."),
            ("Selection", "We prepare a selection of genuine crafts."),
            ("Choose", "Browse at your hotel, no pressure."),
            ("Pack", "Help with packing gifts for the flight."),
        ],
        "included": ["Personal selection", "Delivery to your hotel"],
        "bring": ["Space in your suitcase"],
        "facts": [("Delivery", "To your hotel"), ("Style", "Genuine local crafts"), ("Best for", "Gifts and souvenirs")],
        "faq": [
            ("Can I pay by card?", "Payment options are confirmed with our team on WhatsApp before delivery."),
        ],
    },
}

GENERIC = {
    "tagline": "Planned by our local team, just for you.",
    "story": [
        "Tell us what you have in mind and our local team will plan every detail, from timing and transport "
        "to the right guide for you.",
    ],
    "highlights": ["Local Zanzibar team", "Planned around your dates", "Easy booking on WhatsApp"],
    "plan": [
        ("Message us", "Share your dates and group size on WhatsApp."),
        ("Plan", "We suggest the best options for you."),
        ("Confirm", "Agree the details and the price."),
        ("Enjoy", "We take care of the rest."),
    ],
    "included": [],
    "bring": [],
    "facts": [],
    "faq": [],
}

# Maswali ya kawaida kwa kila ukurasa wa huduma (yanaongezwa baada ya ya huduma yenyewe).
COMMON_FAQ = [
    ("How do I book?", "Tap Book on WhatsApp. Your message arrives with your hotel's reference and our team replies to confirm the details."),
    ("When do I pay?", "Prices and payment are confirmed with our team on WhatsApp before anything is booked."),
]

# ---------------------------------------------------------------- Landing page
ISLAND_GUIDE = [
    ("Spice Island", "Cloves, nutmeg and cinnamon once made Zanzibar one of the richest trading ports of the Indian Ocean."),
    ("Stone Town", "A UNESCO World Heritage Site of carved doors, bazaars and Swahili, Arab and Indian history."),
    ("The ocean", "Warm, turquoise water, coral reefs, sandbanks and dolphins, with tides that reshape the beaches every day."),
    ("Best seasons", "June to October and December to February are dry and sunny. Every month has its own beauty."),
]

WHY_US = [
    ("users", "Local experts", "Guides and drivers who were born on the island and know it best."),
    ("chat", "One message", "Plan everything on WhatsApp. No forms, no apps, no waiting."),
    ("shield", "Trusted partner", "Your request carries your hotel's reference, so everyone is in the loop."),
    ("sparkle", "Made for you", "Private or shared, relaxed or adventurous, every plan fits your trip."),
]

LANDING_FAQ = [
    ("How does booking work?", "Choose an experience and tap Book. WhatsApp opens with a message ready to send, and our team replies to plan the details with you."),
    ("Can you pick me up from my hotel?", "For most excursions and services, yes. Pick-up details are confirmed on WhatsApp."),
    ("When do I pay?", "Prices and payment are agreed with our team on WhatsApp before anything is confirmed. There is nothing to pay on this page."),
    ("Can I plan several days at once?", "Of course. Send one message with everything you would like to do and we will build your days around it."),
]


def editorial_fields(slug: str) -> dict:
    """Maudhui ya mwanzo ya slug, kama maandishi ya fields za DetailPage (kwa seed na migration)."""
    data = STORIES.get(slug)
    if not data:
        return {}
    pairs = lambda rows: "\n".join(f"{a} | {b}" for a, b in rows)  # noqa: E731
    return {
        "tagline": data.get("tagline", ""),
        "story": "\n\n".join(data.get("story", [])),
        "highlights": "\n".join(data.get("highlights", [])),
        "itinerary": pairs(data.get("plan", [])),
        "included": "\n".join(data.get("included", [])),
        "bring": "\n".join(data.get("bring", [])),
        "facts": pairs(data.get("facts", [])),
        "faq": pairs(data.get("faq", [])),
    }


def lines(text: str) -> list[str]:
    return [line.strip().lstrip("-•*").strip() for line in (text or "").splitlines() if line.strip().lstrip("-•*").strip()]


def _pairs(text: str, need_both: bool = True) -> list[tuple[str, str]]:
    """'Kushoto | Kulia' kwa kila mstari. Mstari bila '|' unaachwa (au unakuwa maelezo tu)."""
    rows = []
    for line in lines(text):
        left, sep, right = line.partition("|")
        if sep and left.strip() and right.strip():
            rows.append((left.strip(), right.strip()))
        elif not need_both:
            rows.append(("", line))
    return rows


def story_for(item) -> dict:
    """Maelezo ya ukurasa kutoka fields za huduma; huduma isiyo na maelezo kabisa inapata hatua za jumla."""
    paragraphs = [p.strip() for p in (item.story or "").replace("\r\n", "\n").split("\n\n") if p.strip()]
    story = {
        "tagline": item.tagline.strip() or GENERIC["tagline"],
        "story": paragraphs,
        "highlights": lines(item.highlights),
        "plan": _pairs(item.itinerary, need_both=False),
        "included": lines(item.included),
        "bring": lines(item.bring),
        "facts": _pairs(item.facts),
        "faq": _pairs(item.faq),
    }
    if not any([paragraphs, story["highlights"], story["plan"], story["included"], story["bring"], story["facts"]]):
        story["plan"] = GENERIC["plan"]
    own = (getattr(item, "description", "") or getattr(item, "summary", "") or "").strip()
    story["lede"] = own or story["tagline"]
    story["faq"] = [*story["faq"], *COMMON_FAQ]
    return story
