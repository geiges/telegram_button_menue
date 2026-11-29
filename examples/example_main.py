#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Nov 27 09:37:20 2024

@author: and
"""
import random
import locale
import urllib
import asyncio
from collections import OrderedDict
import dataset
import time
import pandas as pd
import os
import git
import traceback
# from communication import offline_day_clock
from plotting import plot_renewable_share, plot_generation
import logging
import telegram
from core import consecutive_periods
from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update, KeyboardButton, InlineKeyboardButton
from telegram.ext import (
    Application,
    Updater,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
    PollAnswerHandler,
    PollHandler,
    CallbackQueryHandler,
    # Filters
    
)
from telegram.constants import ParseMode
from telegram import ReplyKeyboardMarkup, CallbackQuery
from telegram import ReplyKeyboardRemove
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import config

from menu import add_menue
from language import lang_dict, en_heavy_activities
# plot_renewable_share = core.timedeco(plotting.plot_renewable_share, config.debug)
#%% Logging

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
# set higher logging level for httpx to avoid all GET and POST requests being logged
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

#%% Config

from db import Database
# %% Telegram

#%% Defintitions
icons = {
    'icon_sun': u"\u2600\uFE0F" ,
    'icon_cloud': u"\u2601\uFE0F",
    'icon_cloudy':u"\U0001F324",
    'icon_windy':u"\U0001F32C",
    'icon_hand_wave' : u"\U0001F44B",
    }



#%% Functions

def get_events(df, tz ='CET'):
    # df_utc = df.copy()
    
    # #df.index = df.index.tz_localize(tz, ambiguous=True).tz_convert('UTC')
    # utc_ref = df_utc.index[0].tz_localize(tz).tz_convert('UTC')
    # n_timesteps = len(df_utc.index)
    # utc_index = utc_ref + pd.timedelta_range('0h', f'{n_timesteps}h',freq='h')
    # utc_index = pd.date_range(utc_ref, utc_ref+ pd.Timedelta(f'{n_timesteps-1}h'),freq='h')
    # df_utc.index = utc_index
    
    events = dict()
    for idx, low_df in consecutive_periods(df,'re_share', lambda x : x<config.low_crit):
        
        events[idx] = ('low', df.loc[low_df.index.tz_convert('CET').tz_localize(None)])
    for idx, high_df in consecutive_periods(df,'re_share', lambda x : x>config.high_crit):
        events[idx] = ('high', df.loc[high_df.index.tz_convert('CET').tz_localize(None)])
    
    for idx, surplus_df in consecutive_periods(df,'re_share', lambda x : x>100):
        events[idx] = ('surplus', df.loc[high_df.index.tz_convert('CET').tz_localize(None)])
    
    
    return list(OrderedDict(sorted(events.items())).values())

def get_event_df(df, min_period=config.period_min):
    
    edf = pd.DataFrame(index = pd.MultiIndex(levels=[[],[]],
                          codes=[[],[]],
                          names=['type', 'id']),
                       columns = ['start','end', 'length'])
    
    
    for typ, lambda_criteria in config.event_criteria.items():
        i = 0
        for idx, cons_df in consecutive_periods(df,'re_share', lambda_criteria):
            if len(cons_df) >= min_period:
                hours = int((cons_df.index.max() - cons_df.index.min()).total_seconds()/3600) +1
                edf.loc[(typ,i),:] = (cons_df.index.min(), cons_df.index.max()+ pd.Timedelta('1h'), hours)
                i+=1
            # events[idx] = ('low', df.loc[low_df.index])
   
    
    return edf.sort_values('start')

#%% Classes 

class BaseBot(object):
    
    def __init__(self, token, debug):
        self.last_downloaded = pd.Timestamp.now() - pd.Timedelta('-5h')
        self.debug = debug
        self.languages = {
            'EN' : u"\U0001F1FA\U0001F1F8",
            'DE' : u"\U0001F1E9\U0001F1EA",
            }
        
        self.application = Application.builder().token(token).build()
        self.application = Application.builder().token(token).build()
        
        
        # self.db = Database('sqlite:///' + config.data_dir + 'users.db', debug=debug)
        self.db = Database(config.database_path, debug=debug)
        print(f'Loaded database with {len(self.get_users())} users')

    def _is_admin(self, user_id):
        return (user_id in config.admin_users)
    
    def _is_user(self, user_id):
        
        return self.db.get_table_entry(user_id) is not None
    
    def _download_newest_data(self):
        if self.last_downloaded.hour == pd.Timestamp.now().hour:
            # latest data already downloaded this hour
            return
        else:
            urllib.request.urlretrieve(config.data_sources, config.forecast_data_cachefile)
            # with open(config.update_time_file, 'w') as fid:
            #     fid.write(str(pd.Timestamp.now()))
            self.last_downloaded = pd.Timestamp.now() 
            
    def _load_forecast_data(self):
        save_loaded = False
        if os.path.exists(config.update_time_file):
            
            with open(config.update_time_file, 'r') as fid:
                # last_update = 
                last_update = pd.Timestamp(fid.readlines()[0])
       
            if (pd.Timestamp.now() - last_update) < pd.Timedelta('1h'):
                # load local data
                if self.debug:
                    print('Loading offline dataframe')
                source = config.forecast_data_cachefile
            else:
                #load online data
                if self.debug:
                    print('Loading online dataframe')
                source = config.data_sources
                save_loaded = True
        else:
            source = config.data_sources
            print('Loading online dataframe')
            save_loaded = True
        
        forecast_df = pd.read_json(source)
        
        if save_loaded:
            forecast_df.to_json(config.forecast_data_cachefile)
            with open(config.update_time_file, 'w') as fid:
                fid.writelines(str(pd.Timestamp.now()))
        forecast_df = forecast_df.set_index('time')
        forecast_df.index = pd.DatetimeIndex(forecast_df.index)#.tz_localize('CET')
        
        forecast_df['re_share'] = 100*(forecast_df['wind'] + forecast_df['solar'] + forecast_df['hydropower'] + forecast_df['biomass']) / forecast_df['demand']
        
        return forecast_df
    
    def _get_user_language(self, update):
        user_id = self._get_user_id(update)
        return self.db.get_table_entry(user_id, 'language')
    
    def _get_user_data_from_id(self, update=None, user_id=None, key=None, default=None):
        print(update)

        if user_id is None:
            
            if update is not None: 
                user_id = self._get_user_id(update)
            else:
                raise(Exception('Neiter user_id nor update given'))
        try:
            user_data = self.db.get_table_entry(user_id, key)
            
            if self.debug:
                print(f'Entry value: {user_data}')
            
        except Exception:
            user_data = default
            
        if user_data is None:
            print (f'Using default value for {key}')
            user_data = default
        # if self.debug:
        #     print(f'Found user: {user_data}')
        
        return user_data
    
    def _get_user_data(self, update, key=None,default=None):
        user_id = self._get_user_id(update)
        user_data = self.db.get_table_entry(user_id, key)
           
        if self.debug:
            print(f'Found user: {user_data}')
            
        if user_data is None:
            print (f'Using default value for {key}')
            user_data=default
        return user_data
    
    def get_users(self):
        return self.db.get_table('user')
    
    def list_users(self):
        for user in self.get_users():
            print(user)
    
                        
    def _get_user_id(self, update):
        try:
            
            user_id = update.effective_chat.id
        except :
            user_id = update.poll_answer['user']["id"] 
        
        if self.debug:
            print(f'user_id: {user_id}')
        return user_id
    
    async def _send_reply(self, update, message_dict):
        lang = self._get_user_data(update)['language']
        
        await update.message.reply_text(message_dict[lang])
    
    async def _send_simple_message(self, chat_id, text, parse_mode=None) -> int:
                                # def send_telegram(model_version):
                                
                                
        await self.application.bot.send_message(
            text=text,
            chat_id=chat_id,
            parse_mode=parse_mode
        )

        return 0
    
    async def send_message_and_figure(self, chat_id, figure_path, message):
        
        message = await self.application.bot.send_photo(chat_id=chat_id, 
                                              photo=figure_path,
                                              caption=message,
                                              parse_mode=ParseMode.HTML,)
        
        
        
        new_data = {'tg_id' : chat_id, 
                    "last_forecast_send" : pd.Timestamp.now().strftime('%Y-%m-%d')
                    }
        # check if name in DB is still correct
        if self.db.get_table_entry(chat_id,'name') != message.chat.first_name:
            logger.info('updating user name')
            new_data['name'] = message.chat.first_name
        
        self.db.update_table('user', new_data)
        
        return 0
    
    def set_bot_language(self, language):
        if language == 'DE':
            locale.setlocale(locale.LC_ALL, 'de_DE.utf8')
        elif language == 'EN':
            locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
        elif language == 'FR':
            locale.setlocale(locale.LC_ALL, 'fr_FR.UTF-8')
        else:
            raise(Exception('Language not suported'))
          
    async def message_to_admins(self, text):
        for chat_id in config.admin_users:
            await self._send_simple_message(chat_id, text)
    
class TestBot(BaseBot):

    def __init__(self, token, debug = False):
        
        super(TestBot, self).__init__(token, debug)
        # self.users = list(self.db.get_table('user'))
        
        
    def start(self):
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)
         
class DialogBot(BaseBot):

    def __init__(self, token, debug = False):
        
        super(DialogBot, self).__init__(token, debug)
        
        
        self.restart_flag = False
        
        
        self.polls = dict()
        
        
    
    
  
        
    async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancels and ends the conversation."""
        user = update.message.from_user
        logger.info("User %s canceled the conversation.", user.first_name)
        await update.message.reply_text(
            "Bye! I hope we can talk again some day.",
            reply_markup=ReplyKeyboardRemove(),
        )

        return ConversationHandler.END

    from telegram.ext import CallbackContext
    
  
    
    #%% Admin Dialogs
    async def _diag_show_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Starts the conversation and asks the user about their gender."""
        
        
        if self._is_admin(self._get_user_id(update)):
            
            
            
        
            await update.message.reply_text('\n'.join([
                f'Bot version: {config.bot_version}',
                f'Number of users: {len(self.get_users())} users'
                ]))
        else:
            await update.message.reply_text('Admin access required')
    
    async def killpython(self, update: Update, context: ContextTypes.DEFAULT_TYPE): 
            
        await update.message.reply_text('Killing all python processes')
        os.system('pkill python -9 ')
    
    async def pull_cpf(self, update: Update, context: ContextTypes.DEFAULT_TYPE): 
               
        # await update.message.reply_text('Killing all python processes')
        # os.system('pkill python -9 ')
        
        import subprocess
        output = subprocess.check_output("""
        cd ../clean_power_forecast
        git pull
        """, shell=True)
        await update.message.reply_text(output)
    
            
    async def cat_file(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        with open('../clean_power_forecast/.git/config','r') as fid:
            
            content = fid.readlines()
            await update.message.reply_text(content)
        
    async def restart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if self._get_user_id(update) in config.admin_users:
            
            user_id = self._get_user_id(update)
            
            await self._send_simple_message(user_id, 'Restarting now.')
            print(user_id)
            self.restart_flag = True
            
            open('restart', 'w').close()
            context.application.stop_running()
            
            
        else:
            await update.message.reply_text('Admin access required')
            
    async def show_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if self._get_user_id(update) in config.admin_users:
            
            
            for filename in [f.name for f in os.scandir('data/feedback/')]:
                _, user_id, timestamp = filename.split('__')
                timestamp = timestamp.split('.')[0]
                feedback= open(os.path.join('data/feedback', filename), 'r').readlines()
                message = f'Feedback of user {user_id} from the {timestamp}\n'
                message += '-------\n'
                for line in feedback:
                    message += line + '\n'
                message += '-------'
                await update.message.reply_text(message)
        else:
            await update.message.reply_text('Admin access required')
            
    #%% User Dialogs
    async def diag_information(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Starts the conversation and asks the user about their gender."""
        
        
        db_user = self._get_user_data(update)
        lang = db_user['language']
        
        await update.message.reply_text(lang_dict['message_information'][lang])
        
        
    async def diag_intro(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Starts the conversation and asks the user about their gender."""
        
        if self.debug:
            print(update)
            
       
        if self._is_user(user_id =self._get_user_id(update)):
            #existing user
            user_id = self._get_user_id(update)

            if update.callback_query is not None:
                # comming from language selection
                message = update.callback_query.message
                print(update.callback_query)
                lang = update.callback_query['data']
                
                user = update.callback_query.from_user
                # logger.info("User %s canceled the conversation.", user.first_name)
                
                self.db.update_table('user', 
                           {"tg_id":user_id, 
                            "name" : user.first_name,
                            'language':lang,
                            'info_type': 'event', 
                            'event_type': 'high'}
                           )
                message_id = update.callback_query.message.message_id
                chat_id = update.callback_query.message.chat['id']
                await context.bot.delete_message(chat_id, 
                                                 message_id)
            elif update.message is not None:
                message = update.message
                db_user = self._get_user_data(update)
                lang = db_user['language']
            else:
                raise(Exception)
                
            await message.reply_text(
                lang_dict['message_intro_1'][lang].format(config=config),
                parse_mode=ParseMode.HTML)
            await message.reply_text(
                lang_dict['message_intro_2'][lang],
                )
            await message.reply_text(
                lang_dict['message_intro_3'][lang],
                )
 
            
            return ConversationHandler.END
            
        else:
            #create user
            user_id = self._get_user_id(update)
            from pprint import pprint
            pprint(update)
            user = update.message.from_user
            self.db.add_user(user_id, {'name' : user.first_name})
            
            
            lang_user = update.message.from_user['language_code']
            # lang_user = 'en'
            lang_user = lang_user.upper()
            from menu import keyboard_generator, menue_items
            keyboard = keyboard_generator(menue_items['language_single']['keyboard_layout'], lang=lang_user, lang_dict = lang_dict)
            if lang_user in list(self.languages.keys()):
               
               message_language =  lang_dict["message_language_setup"][lang_user]
               
            else:
                # await update.message.reply_text()
                lang_user = 'EN'
                message_language =  f'I was not able to switch to your native language "{lang_user}" as in your telegram settings. Using English for now (see /setup for available languages)'
               
            
            
        
        # try:
        # lang_text = 
        lang_user = update.message.from_user['language_code']
        # lang_user = 'en'
        lang_user = lang_user.upper()
        from menu import keyboard_generator, menue_items
        if lang_user in list(self.languages.keys()):
           
           message_language =  lang_dict["message_language_setup"][lang_user]
           
        else:
            # await update.message.reply_text()
            lang_user = 'EN'
            message_language =  f'I was not able to switch to your native language "{lang_user}" as in your telegram settings. Using English for now (see /setup for available languages)'
           
        keyboard = keyboard_generator(menue_items['language_single']['keyboard_layout'], lang=lang_user, lang_dict = lang_dict)
        
        user_name = update.message.from_user['first_name']
        await update.message.reply_text(
            text = lang_dict['message_welcome'][lang_user].format(user_name=user_name))
        await update.message.reply_text(
                            text=message_language,
                            reply_markup=keyboard,
                            parse_mode=ParseMode.HTML) 
        return 

    
    async def respond_language_intro(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # def first_step(bot, update):
        lang_sel = str(update.message.text).upper()
        if self.debug:
            print(f'Checking language response: {lang_sel}')
        
        if lang_sel not in list(self.languages.keys()):
            await update.message.reply_text('Sorry I did not understand. Please choose "EN" or "DE"')
            # bot.send_message(
            #     chat_id=update.message.chat_id, 
            #     text='2 + 2 = ?')
            return 0
        else:
            
            user = update.message.from_user
            user_id = update.effective_chat.id
            self.db.update_table('user', 
                       dict(tg_id=user_id, name=user.first_name, language=lang_sel, last_forecast_send='')
                       )
            print('updating DB with:')
            print(dict(tg_id=user_id, name=user.first_name, language=lang_sel, last_forecast_send=''))

            await update.message.reply_text(text=lang_dict['message_thanks_welcome'][lang_sel].format(**locals()))
            
            return 1
    
  
    
    async def update_language_intro(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Stores the location and asks for some info about the user."""
        user = update.message.from_user
        user_language = update.message.text
        
        user_id = update.effective_chat.id
        
        # db_user = self._get_user_data(update)

        
        await update.message.reply_text(
            lang_dict['message_welcome'][user_language]
        )
        
        self.db.update_table('user', 
                   dict(tg_id=user_id, name=user.first_name, language=user_language, last_forecast_send='')
                   )
        # self.db.commit()
        return ConversationHandler.END
    
    async def help_diag(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Starts the conversation and asks the user about their gender."""
        # reply_keyboard = [["Daily overview", "Extreme Events only", "No messages"]]
        
        user_id = update.effective_chat.id
        
        if self.debug:
            print(f'user id: {user_id}')
        try:
            db_user = self._get_user_data(update)
            lang = db_user['language']
            # name =db_user["name"]
        except:
            print('user not found:')
            await self.diag_intro(update, context)
            await self.update_language_intro(update, context)
            db_user = self._get_user_data(update)
            lang = db_user['language']
        name =db_user["name"]
        
            
        
            
        await update.message.reply_text(
            lang_dict['message_help_menu'][lang].format(**locals()),
            disable_web_page_preview=True
            # reply_markup=ReplyKeyboardMarkup(
            #     #keyboard=choices[lang],
            #     resize_keyboard=True,
            #     one_time_keyboard=True,
            #     input_field_placeholder="Updates?",
            # ),
        )
        return 0
     
    async def diag_delete_user(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        
        user = update.message.from_user
        user_select = update.message.text
        
        user_id = update.effective_chat.id
        
        db_user = self._get_user_data(update)
        
        await update.message.reply_text(
            lang_dict['message_delete'][db_user['language']]
        )
        self.db.delete_user(user_id)
        # self.db.update_table('user', 
        #            dict(id=user_id, push_freq=user_select)
        #            )
        # self.db.commit()
        return ConversationHandler.END    
    
    async def diag_power_overview(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        # def send_telegram(model_version):
        
        forecast_df = self._load_forecast_data()

        # figure_path = cpf.plotting.share_bar_plot(model)
        berlin_now = pd.Timestamp.now(tz='CET').tz_localize(None).floor('h')
        lang = self._get_user_data(update, key='language')
        time_extend = self._get_user_data(update, key='time_extend', default=24)
        

        #plot_df =  forecast_df.loc[berlin_now: berlin_now+pd.Timedelta(f'+{time_extend}d')]
        
        figure_path = os.path.join('data','figure_cache', f'generation_{lang}_{time_extend}_{berlin_now.strftime("%Y-%m-%d_%H")}.png')
        
        if not os.path.exists(figure_path):
            if self.debug:
                print(f'creating figure {figure_path}')
            fig, figure_path = plot_generation(forecast_df, berlin_now, language=lang, time_extend=time_extend, figure_path=figure_path)
        
        # fig, figure_path = plot_generation(forecast_df, berlin_now, language=lang)
        
        #share_now = forecast_df.loc[berlin_now, 're_share']
        
        user_id = update.effective_chat.id
        if self.debug:
            print(f'UserID: {user_id}')
        await context.bot.send_photo(user_id, photo=figure_path)
        
    async def send_forecast(self, 
                            update: Update, 
                            context: ContextTypes.DEFAULT_TYPE) -> int:
        
        #TODO add time zone information to shared data and use here accordingly
        forecast_df = self._load_forecast_data()
        
        berlin_now = pd.Timestamp.now(tz='CET').tz_localize(None).floor('h')
        lang = self._get_user_data(update, key='language')
        
        self.set_bot_language(lang)
        
        time_extend = self._get_user_data(update, key='time_extend')
        if time_extend is None:
            time_extend=2
        
        figure_path = os.path.join('data','figure_cache', f're_share_{lang}_{time_extend}_{berlin_now.strftime("%Y-%m-%d_%H")}.png')
        
        if not os.path.exists(figure_path):
            if self.debug:
                print(f'creating figure {figure_path}')
            fig, figure_path = plot_renewable_share(forecast_df, berlin_now, language=lang, time_extend=time_extend, figure_path=figure_path)
        
        plot_df =  forecast_df.loc[berlin_now: berlin_now+pd.Timedelta(f'+{config.n_days_ahead}d')]
        
        share_now = forecast_df.loc[berlin_now, 're_share']
        
        events = get_events(plot_df)
        
        user_id = update.effective_chat.id
        if self.debug:
            print(f'UserID: {user_id}')
        
        
        # Message
        if share_now < 33:
            message = lang_dict['message_high_re'][lang].format(**locals(), **icons)
        elif share_now > 80:
           message = lang_dict['message_med_re'][lang].format(**locals(), **icons)
        else:
            message = lang_dict['message_low_re'][lang].format(**locals(), **icons)
            
        message += lang_dict['message_more_detail'][lang]
        
        if len(events)>0:
            
            event = events[0]
            hours = (event[1].index[0] - berlin_now).total_seconds()/3600
            
            event_string = event[1].index[0].strftime("%A %H:%M")
            if hours >0:
                if event[0] == 'low':
                    message += lang_dict['message_high_to_low_re'][lang].format(**locals())
                if event[0] == 'high':
                    message += lang_dict['message_low_to_high_re'][lang].format(**locals())
                    
            
        # await context.bot.send_message(user_id, message_dict[lang],parse_mode=ParseMode.HTML)
        await self.send_message_and_figure(user_id, figure_path, message)
        
         
    
    async def diag_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        
        user_id = update.effective_chat.id
        
        if self.debug:
            print(f'user id: {user_id}')
        db_user = self._get_user_data(update)
        lang = db_user['language']

        

        await update.message.reply_text(lang_dict['message_feedback'][lang])
        return 0
    
    async def process_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        
        db_user = self._get_user_data(update)
        lang = db_user['language']
        
        
        with open(f'data/feedback/feedback__{self._get_user_id(update)}__{pd.Timestamp.now().strftime("%Y-%m-%d_%H:%M")}.txt','w') as fid: 
            fid.write(update.message.text)
            
        await self._send_reply(update, lang_dict['message_feedback_thx'])
        
        

        return ConversationHandler.END
    
    async def _create_setup_poll(self, option, question, answers, update, context, chat_id=None):
        
        # questions = answers
    
        message = await context.bot.send_poll(
                self._get_user_id(update),
            question,
            answers,
            is_anonymous=False,
            allows_multiple_answers=False,
        )
    
        # Save some info about the poll the bot_data for later use in receive_poll_answer
    
        print(update)
        print(f'Context {context.chat_data}')
        
        if chat_id is None:
            chat_id = update.effective_chat.id
        payload = {
            message.poll.id: {
                "questions": answers,
                "message_id": message.message_id,
                "chat_id":  chat_id,
                "answers": 0,
            }
        }
    
        context.bot_data.update(payload)
        
        self.polls[chat_id, message.poll.id] = option
        
    async def diag_setup_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:

        """Sends a predefined poll"""
        print(update)
        lang = self._get_user_data(update, 'language')
        
        for param, setup in config.user_parameters.items():
            
            await self._create_setup_poll(option=param, 
                                    question=setup['question'][lang], 
                                    answers= list(setup['values'][lang].keys()), 
                                    update=update, 
                                    context=context)
    
        
    async def receive_poll_answer(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Summarize a users poll vote"""
    
        answer = update.poll_answer
        print(f'Bot_data: {context.bot_data}')
        answered_poll = context.bot_data[answer.poll_id]
    
        try:
    
            questions = answered_poll["questions"]
    
        # this means this poll answer update is from an old poll, we can't do our answering then
    
        except KeyError:
    
            return
    
        selected_options = answer.option_ids
    
        answer_string = ""
    
        for question_id in selected_options:
    
            if question_id != selected_options[-1]:
    
                answer_string += questions[question_id] + " and "
    
            else:
    
                answer_string += questions[question_id]
            
        user_id =answer['user']["id"] 
        option = self.polls[( user_id, answer.poll_id)]
        if self.debug:
            print(f'Return information on option {option}')
        
        lang = self._get_user_data(update, key='language')
        
        
        para_value = config.parameter_text_value_mapping[answer_string]
        self.db.update_table('user', 
                   {"tg_id":user_id, 
                    option:para_value}
                   )
        
        
        
        response = {'DE' : f"Setze Option <b>{option} </b> auf '{answer_string}'!",
                    'EN' : f"Setting option <b>{option} </b> to '{answer_string}'!"}
        await context.bot.send_message(
            answered_poll["chat_id"],
            response[lang],
            parse_mode=ParseMode.HTML,
    
        )
        # delete saved poll information
        del self.polls[( answer['user']["id"], answer.poll_id)]
    
        answered_poll["answers"] += 1
    
        # Close poll after three participants voted
    
        if answered_poll["answers"] == 1:
    
            await context.bot.stop_poll(answered_poll["chat_id"], answered_poll["message_id"])
            await context.bot.delete_message(answered_poll["chat_id"], answered_poll["message_id"])
        # print(answered_poll)  
        
        # Dependent setup parameter
        if option in config.dependent_parameters:
            setup = config.dependent_parameters[option]
            if setup['condition'](para_value):
                
                # setup = config.d
                await self._create_setup_poll(option=setup['parameter'], 
                                        question=setup['question'][lang], 
                                        answers= list(setup['values'][lang].keys()), 
                                        update=update, 
                                        context=context, 
                                        chat_id=answered_poll["chat_id"])
            
        
        return True
    

    
    #%% Conversations handlers   
    
    def _conversation_feedback(self):
        handler = ConversationHandler(
            entry_points=[CommandHandler('feedback', self.diag_feedback),
                          # MessageHandler(
                              # filters.Regex("^(DE|EN)$"), diag_lang)
                              ],
            states = {
                0: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.process_feedback)],
                },
            fallbacks=[CommandHandler("cancel", self.cancel)],
        )
        return handler
    
    
    def _conversation_language(self):

        

        lang_handler = ConversationHandler(
            entry_points=[CommandHandler('start', self.diag_intro),
                          # MessageHandler(
                              # filters.Regex("^(DE|EN)$"), diag_lang)
                              ],
            states = {
                0: [MessageHandler(~filters.COMMAND, self.respond_language_intro)],
                # 1: [MessageHandler(None, self.end_language_intro)]
                },
            fallbacks=[CommandHandler("cancel", self.cancel)],
        )
        return lang_handler
    
    # def _conversation_setup(self):
    #     setup_handler = ConversationHandler(
    #         # entry_points=[CommandHandler('start', start)],
    #         entry_points=[CommandHandler('setup', self.diag_setup_poll)],
    #         states={
    #             0: [CallbackQueryHandler(self.diag_setup_poll)],
    #         },
    #         fallbacks=[CommandHandler("cancel", self.cancel)],
    #     per_chat=False,
    #     per_user=True,
    #     )
    #     return setup_handler
    
    # def _conv_help(self):
        
    #     conv_handler = ConversationHandler(
    #         # entry_points=[CommandHandler('start', start)],
    #         entry_points=[MessageHandler('Help', self.diag_help)],
    #         states={
    #             0: [MessageHandler(None, self.diag_help)],
    #             # 1: [MessageHandler(filters.Regex("^(Help|Hilfe)$"), self.diag_help)],
    #             # 2: [MessageHandler(filters.Regex("^(Forecast|Vorhersage)$"), self.diag_forecast)],
    #             # 3: [MessageHandler(filters.Regex("^(Feedback)$"), self.diag_feedback)],
                
    #             # PHOTO: [MessageHandler(filters.PHOTO, photo), CommandHandler("skip", skip_photo)],
    #             # LOCATION: [
    #             #     MessageHandler(filters.LOCATION, give_location),
    #             #     CommandHandler("skip", skip_location),
    #             # ],
    #             # BIO: [MessageHandler(filters.TEXT & ~filters.COMMAND, bio)],
    #         },
    #             fallbacks=[CommandHandler("cancel", self.cancel)],
    #         )
    #     return conv_handler
    
    #%% start dialog
    def start(self):
        # asyncio.run(
        #     self.message_to_admins('DialogBot starting up')
        #     )

        self.application.add_handlers([
            CommandHandler("help", self.help_diag),
            CommandHandler("forecast", self.send_forecast),
            CommandHandler("renewables", self.diag_power_overview),
            self._conversation_feedback(),
            CommandHandler("delete", self.diag_delete_user),
            CommandHandler("information", self.diag_information),
            CommandHandler("restart", self.restart),
            #CommandHandler("catfile", self.cat_file),
            #CommandHandler("killpython", self.killpython),
            #CommandHandler("pullcpf", self.pull_cpf),
            # self._conversation_setup(),
            self._conversation_language(),
            # self._conv_main_options(),
            # CommandHandler("poll", self.diag_poll),
            PollAnswerHandler(self.receive_poll_answer),
            # CommandHandler("loop" , timer),
            CommandHandler("showstatus", self._diag_show_status),
            CommandHandler("showfeedback", self.show_feedback),
            MessageHandler(~filters.COMMAND, self.help_diag),
            CallbackQueryHandler(self.diag_intro, pattern = '|'.join(config.available_languages))
            
            # CommandHandler('menue', self.menue),
            # CallbackQueryHandler(self.button_press)  # handling inline buttons pressing
            ])
        
        add_menue(self)
            
# handling /start command

            #### admin section
            
        # self.application.add_handler()

        self.application.run_polling(allowed_updates=Update.ALL_TYPES,
                                     timeout=30)
    
    def run(self):
    
        try:
            self.start()
        except Exception:
                
            print(f"Warning: Dialog bot failed at {pd.Timestamp.now()}")
            print(traceback.format_exc())

    
    def run_failsave(self):
        # os.makedirs("data", exist_ok=True)
        while True:  # always restart after error
            try:
                self.start()
            except Exception:
                if self.restart_flag:
                    print('Restarting now')
                    break
                print(f"Warning: Dialog bot failed at {pd.Timestamp.now()}")
                print(traceback.format_exc())
                print('Restarting in 60 seconds')
                time.sleep(60)
#%% main 
if __name__ == '__main__':
    # token = config.telegram_token
    token = config.telegram_testing_token

    # DialogBot
    bot = DialogBot(token,debug=True)
    