#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Dec 16 17:50:21 2024

@author: and
"""

en_heavy_activities = {
    'EN' : ['using the dish washer',
            'do the landry',
            'charge the electric car',
            'baking'],
    'DE' : ['wäsche waschen',
            'Geschirr spülen',
            'E-Auto laden',
            'backen'],
    'FR' : ['faire la vaisselle',
            'faire la lessive',
            'charge la voiture électrique',
            'la cuisson au four']}

lang_dict = {
    'button_language': {
        'DE': 'Sprache',
        'EN': 'Language',
        'FR': 'Langue'},
    'button_ger': {
        'DE': 'Deutsch',
        'EN': 'German',
        'FR': 'Allmand'
    },
    'button_eng': {
        'DE': 'Englisch',
        'EN': 'English',
        'FR': 'Anglais'
    },
    'button_fre': {
        'DE': 'Französisch',
        'EN': 'French',
        'FR': 'Francais'
    },
    'button_nodification': {
        'DE': 'Benachrichtigungen',
        'EN': 'Nodifications',
        'FR': 'Notifications'
    },
    'button_timeframe': {
        'DE': 'Vorhersagezeitraum',
        'EN': 'Forecast timeframe',
        'FR': 'Période de prévision'
    },
    'button_close': {
        'DE': 'Schließen',
        'EN': 'Close',
        'FR': 'Fermer'
    },
    'button_back': {
        'DE': 'Zurück',
        'EN': 'Back',
        'FR': 'Retour'
    },
    'button_daily': {
        'DE': 'Täglich Vorhersage',
        'EN': 'Daily forecast',
        'FR': 'Prévision quotidienne'
    },
    'button_event': {
        'DE': 'Empfehlungen',
        'EN': 'Recomondations',
        'FR': 'Recommandations'
    },
    'button_none': {
        'DE': 'Gar nicht',
        'EN': 'Not at all',
        'FR': 'Pas du tout'
    },
    'button_high_re': {
        'DE': 'Zeiten mit Überschuss an Erneuerbare Strom',
        'EN': 'Periods with a surplus of renewables',
        'FR': 'Périodes de surplus d\'électricité renouvelable'
    },
    'button_low_re': {
        'DE': 'Zeiten um Strom sparen',
        'EN': 'Times to best save electricity',
        'FR': 'Périodes pour économiser l\'électricité'
    },
    'button_one_day': {
        'DE': '1 Tag',
        'EN': '1 day',
        'FR': '1 jour'
    },
    'button_two_days': {
        'DE': '2 Tage',
        'EN': '2 days',
        'FR': '2 jours'
    },
    'button_three_days': {
        'DE': '3 Tage',
        'EN': '3 days',
        'FR': '3 jours'
    },
    'heading_main': {
        'DE': 'Einstellungen:',
        'EN': 'Settings:',
        'FR': 'Paramètres:'
    },
    'heading_language': {
        'DE': 'Wähle deine Sprache',
        'EN': 'Choose your language',
        'FR': 'Choisissez votre langue'
    },
    'heading_nodification': {
        'DE': 'In welcher Art möchtest du informiert werden?',
        'EN': 'What kind of information would you like?',
        'FR': 'Quel type d\'information souhaitez-vous recevoir ?'
    },
    'heading_delivery': {
        'DE': 'Wann möchtest du täglich informiert werden?',
        'EN': 'When would you like to receive messages?',
        'FR': 'Quand souhaitez-vous recevoir les messages quotidiens ?'
    },
    'heading_event_type': {
        'DE': 'Über welche Ereignisse möchtest du informiert werden?',
        'EN': 'About what typs of events would you like to be informed?',
        'FR': 'Sur quels types d\'événements souhaitez-vous être informé ?'
    },
    'heading_time_extend': {
        'DE': 'Wie weit soll die Vorhersage in die Zukunft reichen?',
        'EN': 'How far should the forecast look ahead?',
        'FR': 'Quelle doit être la durée de la prévision ?'
    },
    'message_high_re': {
        'DE': 'Derzeit sind nur <b>{share_now:2.0f}%</b> des Stroms erneuerbar{icon_cloud}. Spare wenn möglich Strom". ',
        'EN': 'Currently only <b>{share_now:2.0f}%</b> of the electricity are renewable{icon_cloud}, if possible save electricity',
        'FR': 'Actuellement, seulement <b>{share_now:2.0f}%</b> de l\'électricité est renouvelable{icon_cloud}. Économisez l\'électricité si possible'
    },
    'message_med_re': {
        'DE': 'Derzeit sind <b>{share_now:2.0f}%</b> des Stroms erneuerbar{icon_sun}. Jetzt ist eine gute Zeit um sinnvoll Strom zu verbrauchen. ',
        'EN': 'Currently <b>{share_now:2.0f}%</b> of the electricity are renewable{icon_sun}. Now it is a good time to meaninfull use electrcity',
        'FR': 'Actuellement, <b>{share_now:2.0f}%</b> de l\'électricité est renouvelable{icon_sun}. C\'est maintenant un bon moment pour utiliser l\'électricité de manière rationnelle'
    },
    'message_low_re': {
        'DE': 'Derzeit sind <b>{share_now:2.0f}%</b> des Stroms erneuerbar{icon_cloudy}.',
        'EN': 'Currently <b>{share_now:2.0f}%</b> of the electricity are renewable{icon_cloudy}',
        'FR': 'Actuellement, <b>{share_now:2.0f}%</b> de l\'électricité est renouvelable{icon_cloudy}'
    },
    'message_more_detail': {
        'DE': '<i>(Mehr Details hier: /renewables)</i>',
        'EN': '<i>(More details here: /renewables)</i>',
        'FR': '<i>(Plus de détails ici : /renewables)</i>'
    },
    'message_high_to_low_re': {
        'DE': ' Ab {event_string} (in {hours:1.0f}h) lohnt es sich sehr Strom zu sparen.',
        'EN': ' From {event_string} (in {hours:1.0f}h), saving power would be highly valueable.',
        'FR': ' À partir de {event_string} (dans {hours:1.0f}h), il sera très avantageux d\'économiser l\'électricité.'
    },
    'message_low_to_high_re': {
        'DE': ' Wenn möglich kannst du stromintensive Aktivitäten ab {event_string} (in {hours:1.0f}h) einplanen.',
        'EN': ' If possible, plan electricity intensive activities for the  {event_string} (in {hours:1.0f}h) onwards.',
        'FR': " Si possible, planifiez vos activités à forte intensité d'électricités à partir de {event_string} (dans {hours:1.0f}h).",
    },
    'message_information': {
        'DE': ' '.join(['In Deutschland schwankt der Anteil von erneuerbarem Strom an der Stromerzeugung erheblich.',
                       'Egal ob du beim Ökostrom- oder Grundanbieter bist, erhältst du physikalisch je nach Zeitpunkt sehr dreckigen oder sehr sauberen Strom.',
                       'Zu vielen Zeitpunkten müssen Wind- und Solarstrom sogar schon abgeriegelt werden, wenn sie den Bedarf überschreiten. \n\n',
                       'Wenn du also Wäsche wäschst wenn der Strom von Wind und Sonne produziert wird und nicht wenn Kohle und Gas dafür verwendet wird, leistest du einen Beitrag zum Klimaschutz.',
                       'Im /forecast markiere ich Zeiten mit sehr hohen und sehr niedrigen Anteilen von Erneuerbaren Energien um dir dabei zu helfen.',
                       'Starte deine Wäsche, den Geschirrspüler oder lade dein E-Auto dann, wenn du das Klima schonst.']),
        'EN': ' '.join(['In Germany, the share of rennewables in electricity generation fluctuates between less than 10% and can even increase the total demand.',
                       'Regardless of your electricity provider, you will physically receive very dirty or very clean electricity depending on the time.',
                       'In addition, wind and solar energy are increasingly being curtailed if there is too much available.\n\n',
                       'So if you do your laundry when the electricity is produced by wind and solar and not when coal and gas are used for it, you are making a contribution to climate protection. ',
                       'In the forecast, I will mark times with very high and very low shares of renewable energies to help you',
                       'So sift activities like washing laundry, charging an electric car or running the dishwasher to climate-friendly times.']),
        'FR': ' '.join(['En Allemagne, la part des énergies renouvelables dans la production d\'électricité varie considérablement.',
                       'Peu importe que vous ayez souscrit à l\'électricité verte ou à un fournisseur standard, vous recevez physiquement de l\'électricité plus ou moins propre selon le moment.',
                       'À certains moments, l\'énergie éolienne et solaire doit même être limitée lorsqu\'elle dépasse les demande d\'électricité. \n\n',
                       'Donc, si vous faites votre lessive quand l\'électricité est produite par le vent et le soleil plutôt que par le charbon et le gaz, vous contribuez à la protection du climat.',
                       'Dans les /forecast, je marquerai les périodes avec des parts très élevées et très faibles d\'énergies renouvelables pour vous aider.',
                       'Lancez votre lessive, votre lave-vaisselle ou chargez votre voiture électrique aux moments les plus respectueux du climat.'])
    },
    'message_language_setup': {
        'DE': 'Dein Telegram ist auf Deutsch eingestellt, nutze /setup wenn du eine andere Sprache bevorzugst.',
        'EN': 'Your Telegram is set to English, use /setup if you prefere another language.',
        'FR': 'Votre Telegram est configuré en français, utilisez /setup si vous préférez une autre langue.'
    },
    'message_intro_1': {
        'DE': "Hi, ich bin der <b>CleanPowerBot</b> ({config.bot_version}). Ich bin 100% Nicht-KI, also sei bitte nachsichtig" + u"\U0001F609" + ' und gib gerne /feedback für Verbesserungen.',
        'EN': "Hi, am the <b>CleanPowerBot</b> ({config.bot_version}). I am 100% non-AI, so please be forgiving " + u"\U0001F609" + ' and please provide /feedback for improvements.',
        'FR': "Salut, je suis le <b>CleanPowerBot</b> ({config.bot_version}). Je suis 100% non-IA, alors soyez indulgent" + u"\U0001F609" + "et n'hésitez pas à nous faire part de vos commentaires (/feedback) sur les améliorations."
    },
    'message_intro_2': {
        'DE': " ".join(["Ich biete Informationen über den Anteil der erneuerbaren Energien im deutschen Stromnetz.",
                       "Ich aktualisiere meine Vorhersage jeden Abend und melde mich wenn sehr viel erneuerbarer Strom erzeugt wird.",
                       "Mit dem Kommando /forecast kannst du jederzeit die Vorhersage für die nächsten 24h erhalten.",
                       "Oder du nutzt die Einstellungen /setup um, je nach Wunsch, automatisch Informationen zu erhalten.\n \n"]),
        'EN': " ".join(["I provide you with information about the German share of renewables in electricity.",
                       "I will update my forecast each day in the evening and will let you know about high renewable production.",
                       "Use the command /forecast anytime to access the forcast for the next 24h.",
                       "Or you go to /setup and decide for a subscription.\n \n"]),
        'FR': " ".join(["Je peux vous fournir des informations sur la part des énergies renouvelables dans le réseau électrique allemand.",
                       "Je mets à jour mes prévisions chaque martin et soir et je m'alerte lorsqu'une très grande quantité d'électricité renouvelable est produite.",
                       "Avec la commande /forecast, vous pouvez obtenir à tout moment les prévisions pour les prochaines 24h.",
                       "Ou utilisez les paramètres /setup pour recevoir automatiquement des informations selon vos préférences.\n \n"])
    },
    'message_intro_3': {
    'DE': " ".join(["Jeder verbraucht Strom und manche Aktivitäten lassen sich zeitlich verschieben.",
                    "Wind- und Sonnenstrom wird heute schon immer öfters abgeriegelt weil er nicht verbraucht werden kann und bleibt damit ungenutzt,",
                    "Wenn du also zu diesen Zeiten deine Wäsche wäschst oder dein E-Auto lädst, nutzt du sauberen Ökostrom, statt zu anderen Zeiten fossilen Strom.",
                    'Damit kannst du heute schon Emissionen einsparen ohne weniger Strom zu verbrauchen und einen Beitrag zum Klimaschutz leisten.']),
    'EN': " ".join(["Everyone uses electricity and some activities can be shifted in time.",
                    "Nowadays, wind and solar power are increasingly being curtailed and remain unused because they cannot be used.",
                    "So if you do your laundry or charge your electric car during these times, you're using clean green electricity instead of fossil-based power at other times.",
                    "This way, you can already save emissions today without consuming less electricity and make a contribution to climate protection."]),
    'FR': " ".join(["Tout le monde utilise de l'électricité et certaines activités peuvent être décalées dans le temps.",
                    "Dans nos jour, l'énergie éolienne et solaire est de plus en plus souvent bridée et reste inutilisée car elle ne peut pas être consommée.",
                    "Donc, si vous faites votre lessive ou chargez votre voiture électrique pendant ces périodes, vous utilisez de l'électricité verte propre plutôt que de l'électricité fossile à d'autres moments.",
                    "Ainsi, vous pouvez déjà réduire vos émissions aujourd'hui sans consommer moins d'électricité et contribuer à la protection du climat."])
    },
    'message_thanks_welcome': {
        'DE': 'Danke schön. Willkommen {user.first_name}!',
        'EN': 'Thank you. Welcome {user.first_name}',
        'FR': 'Merci. Bienvenue {user.first_name}!'
    },
    'message_welcome': {
        'DE': 'Willkommen {user_name}!',
        'EN': 'Welcome {user_name}',
        'FR': 'Bienvenue {user_name}!'
    },
    'message_help_menu': {
        'DE': '\n'.join(['Hallo {name}, wie kann ich dir helfen?. Wähle unter den folgenden Optionen aus:',
                        '/help Hilfe',
                        '/setup Einstellungen zu Benachrichtigungen',
                        '/forecast Bekomme jetzt eine Vorhersage',
                        '/information Erfahre mehr über unsere Idee',
                        '/feedback Gib uns Feedback und Anregungen',
                        '/delete Lösche all deine Daten bei uns',
                        'Für mehr Informationen besuche uns auf http://www.ecowhen.de']),
        'EN': '\n'.join(['Hello {name}, how can I help you? Choose from the following options:',
                        '/help Help page',
                        '/setup Setup of notifications',
                        '/forecast Get forecast now',
                        '/information Learn more about our idea',
                        '/feedback Give us feeback',
                        '/delete Delete all your data',
                        'For more information visit us on http://www.ecowhen.de']),
        'FR': '\n'.join(['Bonjour {name}, comment puis-je vous aider ? Choisissez parmi les options suivantes :',
                        '/help Page d\'aide',
                        '/setup Configuration des notifications',
                        '/forecast Obtenir les prévisions maintenant',
                        '/information En savoir plus sur notre idée',
                        '/feedback Donnez-nous votre avis',
                        '/delete Supprimez toutes vos données',
                        'Pour plus d\'informations, visitez http://www.ecowhen.de'])
    },
    'message_delete': {
        'DE': 'Ich habe alle deine Date gelöscht. Um dich neu anzumelden nutzte /start. Bis bald',
        'EN': 'I deleted all your data. To restart use /start. See you!',
        'FR': 'J\'ai supprimé toutes vos données. Pour vous réinscrire, utilisez /start. À bientôt !'
    },
    'message_feedback': {
        'DE': "Welche Anregungen und Kritik hast du? Schreibe alles in den Chat und ich leite deine Feedback sofort weiter.",
        'EN': "What feedback or questions do you have for us? Write all in the chat and I will convey the message.",
        'FR': "Quelles suggestions et critiques avez-vous ? Écrivez tout dans le chat et je transmettrai votre feedback immédiatement."
    },
    'message_feedback_thx': {
        'DE': 'Danke für dein Feedback!',
        'EN': 'Thank you for your feedback!',
        'FR': 'Merci pour votre feedback !'},
    'plot_save_power' : {
        'DE' : 'Strom<br>sparen',
        'EN' : "Save<br>Power",
        'FR' : "économiser<br>l'électricité"
    },
   'plot_now': {
        'EN': "<b>`Now</b>",
        'DE': "<b>`Jetzt</b>",
        'FR': "<b>`Maintenant</b>"
    },
    'plot_use_power': {
        'EN': "Use<br>power",
        'DE': "Strom<br>nutzen",
        'FR': "Utiliser<br>l'électricité"
    },
    'plot_share_heading': {
        'EN': "Expected renewable share of electricity [%] <br> <sup>{now_string} (by ecowhen.de)</sup>",
        'DE': "Voraussichtlicher erneuerbare Stromanteil [%] <br> <sup>{now_string} (by ecowhen.de)</sup>",
        'FR': "Part prévue de l'électricité renouvelable [%] <br> <sup>{now_string} (by ecowhen.de)</sup>"},
    'plot_biomass': {
           'EN': "Biomasss",
           'DE': "Biomasse",
           'FR': "Biomasse"
    },
    'plot_hydro': {
        'EN': "Wasserkraft",
        'DE': "Hydropower",
        'FR': "Hydroélectricité"
    },
    'plot_wind': {
        'EN': "Wind",
        'DE': "Wind",
        'FR': "Éolien"
    },
    'plot_solar': {
        'DE': "Solar",
        'EN': "Solar",
        'FR': "Solaire"
    },
    'plot_residual': {
        'DE': "Residuallast",
        'EN': "Residual Load",
        'FR': "Charge résiduelle"
    },
    'plot_demand': {
        'DE': "Stromverbrauch",
        'EN': "Demand",
        'FR': "Consommation"
    },
    'plot_power': {
        'DE': "Leistung [MW]",
        'EN': "Power [MW]",
        'FR': "Puissance [MW]"
    },

    'plot_forecast_subheading': {
        'DE': "Strommix Vorhersage<br> <sup>{now_string} (by ecowhen.de)</sup>",
        'EN': "Electricity Mix Forecast<br> <sup>{now_string} (by ecowhen.de)</sup>",
        'FR': "Prévision du mix électrique<br> <sup>{now_string} (by ecowhen.de)</sup>"
    },
    'energy_residual': {
        'DE': "Residuallast",
        'EN': "Residual Load",
        'FR': "Charge résiduelle"
    },
    'surplus_message': {
        'EN': 'Hey {surname}{icon_hand_wave}.\nThe predicted renewable generation will exceed the demand in {hours_until} hours ({event_date}) for a duration of {period_length}. When you plan energy intensive activities like  "{activity}" in that time you will help to use more renewables and will cause fewer CO2 emissions.',
        'DE': 'Hey {surname}{icon_hand_wave}.\nMeine Vorhersage sagt, dass wir ab {event_date} für {period_length} Stunden mehr Strom aus Erneuerbaren erzeugt werden kann als wir normalerweise verbrauchen. Wenn du also stromintenive Aktivitäten wie "{activity}" dann einplanst, verbrauchst du sonst überschüssigen Strom und sparst dadurch CO2 ein.',
        'FR': 'Hey {surname}{icon_hand_wave}.\nMes prévisions indiquent qu\'à partir de {event_date} et pendant {period_length} heures, nous pourrons produire plus d\'électricité à partir de sources renouvelables que nous n\'en consommons normalement. Donc si tu prévois des activités gourmandes en électricité comme {activity} à ce moment-là, tu consommeras sinon un surplus d\'électricité et tu économiseras ainsi du CO2.'
    },
    'label': {
        'EN': "text",
        'DE': "text",
        'FR': "texte"
    },
}