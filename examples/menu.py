#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec 11 20:20:36 2024

@author: and
"""
import  config 
from language import lang_dict
from collections import OrderedDict
# from telegram.ext import CommandHandler, CallbackQueryHandler
# from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton,InputMediaPhoto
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
    
)
from telegram.constants import ParseMode
from telegram import ReplyKeyboardMarkup, CallbackQuery
from telegram import ReplyKeyboardRemove
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from functools import partial

import tinydb


    

#%% Functions
def try_int_float(val):
    if isinstance(val, str):
        try:
            return int(val)
        except:
            try:
                return float(val)
            except:
                return val
    else:
        return val
    
def print_select(update, context, bot):
    query = update.callback_query
    print(1)
    if query is not None:
        print(f'sel{query["data"]}')

def save_parameter(update, context, parameter, additional_setup, bot):
    user_id = bot._get_user_id(update)
    query = update.callback_query
    if '__' in query["data"]: 
        para_value = try_int_float(query["data"].split('__')[-1])
        data_to_submit = {"tg_id":user_id, 
                           parameter:para_value}
        data_to_submit.update(additional_setup)
        bot.db.update_table('user', 
                   data_to_submit
                   )

def toggle_parameter(update, context, parameter, additional_setup, bot):
    user_id = bot._get_user_id(update)
    query = update.callback_query
    print(query["data"])
    # if 'toggle' in query["data"]: 
        # para_value = query["data"].split('__')[-1]
       
        
    old_data = bot.db.get_table_entry( user_id, key = parameter)
    print(old_data)
    
    if old_data is None :
        new_data = 'yes'
    elif old_data == 'yes':
        new_data = 'no'
    elif  old_data == 'no':
        new_data = 'yes'
    data_to_submit = {"tg_id":user_id, 
                       parameter:new_data}
    
    data_to_submit.update(additional_setup)
    bot.db.update_table('user', 
               data_to_submit
               )


def keyboard_generator(key_layout, lang, lang_dict, suffixes=dict()):

    button_rows = list()
    for row in key_layout:
        button_columns = list()
        for col in row:
            if 'text' in col.keys():
                #direct tmedext
                text = col['text']
            else:
                # translation
                text = lang_dict[col['text_id']][lang]
                if col['text_id'] in suffixes.keys():
                    text += suffixes[col['text_id']]
            button_columns.append(InlineKeyboardButton(text = text,
                                                       callback_data = col['callback_data']))
            
        button_rows.append(button_columns)
    return InlineKeyboardMarkup(button_rows)

def create_menu_start(keyboard_layout, heading_id, **kwargs):
    
    async def start_menu(update, context, bot):
        lang = bot._get_user_language(update)
        keyboard = keyboard_generator(keyboard_layout, lang, lang_dict)
        
        if 'image_path' in kwargs.keys():
            
            await update.message.reply_photo(photo=kwargs['image_path'],
                                            caption = lang_dict[heading_id][lang],
                                            reply_markup=keyboard)
        else:
            await update.message.reply_text(text = lang_dict[heading_id][lang],
                                            reply_markup=keyboard)
            
    return start_menu

async def end_menu(update,context):
    #print(update.callback_query.message.message_id)
    message_id = update.callback_query.message.message_id
    chat_id = update.callback_query.message.chat['id']
    await context.bot.delete_message(chat_id, 
                                     message_id)
            
def create_menu_item(keyboard_layout, 
                     heading_id, 
                     save_func_call=None, 
                     parameter=None, 
                     show_settings=False,
                     additional_setup=dict(), **kwargs):
    
    # if save_func_call is not None:
    async def standart_menu(update,context, bot):
      
        
        if save_func_call is not None:
            save_func_call(update, context, parameter, additional_setup, bot)
        lang = bot._get_user_language(update)
        try: 
            selected = bot._get_user_data(update, parameter)
            #print(f'selected {selected}')
        except Exception:
            import traceback
            traceback.format_exc()
            selected = None
                
        query = update.callback_query
        if query is not None:
            await query.answer()
      
        # show_settings = True
        disp_message = lang_dict[heading_id][lang]
        if (selected is not None) and show_settings:
            disp_message +='\n'
            print(type(selected))
            if isinstance(selected, tinydb.table.Document):
                for para in set(config.all_parameters).intersection(selected.keys()):
                    if selected[para] != '':
                        disp_message += f'{para} : <b>{selected[para]}</b>\n'.replace("'","")
            else:
                #single para
                disp_message += f' (selected: <b>{selected}</b>)'
        print(disp_message)
        
        suffixes = dict()
        
        for row in keyboard_layout:
            for col in row:
                if 'show_para' in col.keys():
                    para_value = bot._get_user_data_from_id(update=update, key=parameter)
                    print(para_value)
                    # keyboard_layout[0][0] +
                    suffixes['button_switch'] = f' ({para_value})'
        
        keyboard = keyboard_generator(keyboard_layout, lang, lang_dict, suffixes)
        if 'image_path' in kwargs.keys():
            await query.message.edit_media(media=InputMediaPhoto(open(kwargs['image_path'],'rb'),
                                                                 caption=disp_message),
                                           reply_markup=keyboard)
            # from telebot import types

            # query.edit_message_media(media=types.InputMediaPhoto(kwargs['image_path']))
        else:
            await query.edit_message_text(
                            text= disp_message,
                            reply_markup=keyboard,
                            parse_mode=ParseMode.HTML)
      
    return standart_menu


#%% Menu items
menue_items = {
    'main' : {
        'pattern' : 'main',
        'keyboard_layout' :
            [[dict(text_id ='button_language', callback_data='a1')],
             [dict(text_id ='button_nodification', callback_data='b1')],
             [dict(text_id = 'button_timeframe', callback_data='c1')],
             [dict(text_id ='button_close', callback_data='end')]],
        'heading_id' : 'heading_main',
        'show_settings' : False,
        },
    'language_single' : {
        'pattern' : 'language_single',
        'keyboard_layout' :
            [[dict(text_id ='button_ger', callback_data='DE'),
              dict(text_id ='button_eng', callback_data='EN'),
              dict(text_id ='button_fre', callback_data='FR')]],
        'heading_id' : 'heading_language',
        'save_func_call' : save_parameter,
        'parameter' : 'language',
        'show_settings' : True,},    
    'language' : {
        'pattern' : '^a1',
        'keyboard_layout' :
            [[dict(text_id ='button_ger', callback_data='a1__DE')],
             [dict(text_id ='button_eng', callback_data='a1__EN')],
             [dict(text_id ='button_fre', callback_data='a1__FR')],
             [dict(text_id ='button_back', callback_data='main')]],
        'heading_id' : 'heading_language',
        'save_func_call' : save_parameter,
        'parameter' : 'language',
        'show_settings' : True,},
    
    'nodification_type' : {
        'pattern' : '^b1$|^b1__none$|^b1__event$',
        'keyboard_layout' : 
            [[dict(text_id ='button_daily', callback_data='b1_a1__daily')],
             [dict(text_id ='button_event', callback_data='b1__event')],
             [dict(text_id ='button_none', callback_data='b1__none')],
             [dict(text_id ='button_back', callback_data='main')]],
        'heading_id' : 'heading_nodification',
        'save_func_call' : save_parameter,
        'parameter' : 'info_type',
        'show_settings' : True,
        },
    
    'delivery_hour' : {
        'pattern' : '^b1_a1',
        'keyboard_layout' : 
            [[dict(text ='8:00', callback_data='b1_a1__8'), dict(text ='18:00', callback_data='b1_a1__18')],
             [dict(text ='10:00', callback_data='b1_a1__10'), dict(text ='20:00', callback_data='b1_a1__20')],
             [dict(text ='12:00', callback_data='b1_a1__12'), dict(text ='22:00', callback_data='b1_a1__22')],
             [dict(text_id ="button_back", callback_data='main')]],
        'heading_id' : 'heading_delivery',
        'save_func_call' : save_parameter,
        'parameter' : 'delivery_hour',
        'show_settings' : True,
        'additional_setup' : {'info_type' : 'daily',
                              'event_type' : ''}
        },
   'event_type' : {
       'pattern' : '^b1_a2',
       'keyboard_layout' :
           [[dict(text_id ='button_low_re', callback_data='b1_a2__low')],
            [dict(text_id ='button_high_re', callback_data='b1_a2__high')],
            [dict(text_id ='button_back', callback_data='main')]],
       'heading_id' : 'heading_event_type',
       'save_func_call' : save_parameter,
       'parameter' : 'event_type',
       'show_settings' : True,
       'additional_setup' : {'info_type' : 'event',
                             'delivery_hour' : ''}
       },
   
   'time_extend' : {
       'pattern' : '^c1',
       'keyboard_layout' : 
           [[dict(text_id ='button_one_day' , callback_data='c1__1'),
             dict(text_id ='button_two_days' , callback_data='c1__2'),
             dict(text_id ='button_three_days' , callback_data='c1__3')],
            [dict(text_id ='button_back', callback_data='main')]],
       'heading_id' : 'heading_time_extend',
       'save_func_call' : save_parameter,
       'parameter' : 'time_extend',
       'show_settings' : True,},
    }

      
def add_menue(bot):
    
    #%%
           setup = menue_items['main']
           bot.application.add_handlers([
               CommandHandler('setup',  partial(create_menu_start(**setup), bot=bot)),
               CallbackQueryHandler(end_menu, pattern = 'end')
               ])
           
           for key, setup in menue_items.items():
               
               bot.application.add_handler(
                   CallbackQueryHandler(partial(create_menu_item(**setup), bot=bot),
                       pattern = setup['pattern'])
                   )   
