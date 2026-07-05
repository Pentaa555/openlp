# -*- coding: utf-8 -*-

##########################################################################
# OpenLP - Open Source Lyrics Projection                                 #
# ---------------------------------------------------------------------- #
# Copyright (c) 2008 OpenLP Developers                                   #
# ---------------------------------------------------------------------- #
# This program is free software: you can redistribute it and/or modify   #
# it under the terms of the GNU General Public License as published by   #
# the Free Software Foundation, either version 3 of the License, or      #
# (at your option) any later version.                                    #
#                                                                        #
# This program is distributed in the hope that it will be useful,        #
# but WITHOUT ANY WARRANTY; without even the implied warranty of         #
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the          #
# GNU General Public License for more details.                           #
#                                                                        #
# You should have received a copy of the GNU General Public License      #
# along with this program.  If not, see <https://www.gnu.org/licenses/>. #
##########################################################################
"""
Package to test the openlp.core.ui.media.mediatab package.
"""
from openlp.core.ui.media.mediatab import MediaTab
from openlp.core.ui.settingsform import SettingsForm


def test_creation(settings):
    """
    Test that the Media Tab is created.
    """
    # GIVEN: A new Media Tab
    settings_form = SettingsForm(None)

    # WHEN: I create a media tab
    media_tab = MediaTab(settings_form)

    # THEN:
    assert "Media" == media_tab.tab_title, 'The tab title should be Media'


def test_high_quality_preview_defaults_unchecked(settings):
    """
    Test that the high quality preview checkbox defaults to unchecked.
    """
    # GIVEN: Default settings and a new Media Tab (load() runs as part of construction)
    settings_form = SettingsForm(None)

    # WHEN: The tab is created
    media_tab = MediaTab(settings_form)

    # THEN: The checkbox should be unchecked by default
    assert media_tab.high_quality_preview_check_box.isChecked() is False


def test_high_quality_preview_load_reflects_existing_true_value(settings):
    """
    Test that load() checks the box when the setting is already True.
    """
    # GIVEN: The setting is already True
    settings.setValue('media/live preview high quality', True)
    settings_form = SettingsForm(None)

    # WHEN: The tab is created (load() runs as part of construction)
    media_tab = MediaTab(settings_form)

    # THEN: The checkbox should be checked
    assert media_tab.high_quality_preview_check_box.isChecked() is True


def test_high_quality_preview_save_persists_checked_state(settings):
    """
    Test that checking the box and calling save() persists True to settings.
    """
    # GIVEN: A Media Tab with the checkbox unchecked (the default)
    settings_form = SettingsForm(None)
    media_tab = MediaTab(settings_form)

    # WHEN: The checkbox is checked and save() is called
    media_tab.high_quality_preview_check_box.setChecked(True)
    media_tab.save()

    # THEN: The setting should be updated
    assert settings.value('media/live preview high quality') is True
