# Copyright 2014 Doug Latornell and The University of British Columbia

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

#    http://www.apache.org/licenses/LICENSE-2.0

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for ECget SOG_weather module.
"""
import math
try:
    import unittest.mock as mock
except ImportError:     # pragma: no cover; happens for Python < 3.3
    import mock

import arrow
import cliff
import pytest


@pytest.fixture
def cmd_base():
    import ecget.SOG_weather
    return ecget.SOG_weather.SOGWeatherCommandBase(
        mock.Mock(spec=cliff.app.App), [])


@pytest.fixture
def sh_wind():
    import ecget.SOG_weather
    return ecget.SOG_weather.SandHeadsWind(mock.Mock(spec=cliff.app.App), [])


@pytest.fixture
def yvr_air_temp():
    import ecget.SOG_weather
    return ecget.SOG_weather.YVRAirTemperature(
        mock.Mock(spec=cliff.app.App), [])


@pytest.fixture
def yvr_cf():
    import ecget.SOG_weather
    return ecget.SOG_weather.YVRCloudFraction(
        mock.Mock(spec=cliff.app.App), [])


@pytest.fixture
def yvr_rel_hum():
    import ecget.SOG_weather
    return ecget.SOG_weather.YVRRelativeHumidity(
        mock.Mock(spec=cliff.app.App), [])


@pytest.mark.use('cmd_base')
class TestSOGWeatherCommandBase(object):
    def test_get_parser(self, cmd_base):
        parser = cmd_base.get_parser('ecget wind')
        assert parser.prog == 'ecget wind'

    @mock.patch('ecget.weather_amqp.get_queue_name', return_value='foo')
    @mock.patch('ecget.weather_amqp.DatamartConsumer')
    def test_take_action_makes_consumer(self, mock_DC, mock_q_name, cmd_base):
        cmd_base.handle_msg = mock.Mock()
        cmd_base.take_action(mock.Mock(lifetime=42))
        mock_DC.assert_called_once_with(
            queue_name='foo',
            routing_key=None,
            msg_handler=cmd_base.handle_msg,
            lifetime=42,
        )

    @mock.patch('ecget.weather_amqp.get_queue_name', return_value='foo')
    @mock.patch('ecget.weather_amqp.DatamartConsumer')
    def test_take_action_runs_consumer(self, mock_DC, mock_q_name, cmd_base):
        cmd_base.handle_msg = mock.Mock()
        cmd_base.take_action(mock.Mock(lifetime=42))
        mock_DC().run.assert_called_once_with()


@pytest.mark.usefixture('sh_wind')
class TestSandHeadsWind(object):
    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_log_msg_body_to_debug(self, mock_DM, sh_wind, monkeypatch):
        def fake_calc_hourly_winds(raw_data):
            return []

        def fake_output_results(data):
            return None

        monkeypatch.setattr(sh_wind, '_calc_hourly_winds', fake_calc_hourly_winds)
        monkeypatch.setattr(sh_wind, 'output_results', fake_output_results)
        sh_wind.log = mock.Mock()
        sh_wind.handle_msg('body')
        sh_wind.log.debug.assert_called_once_with('body')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_driver_mgr(self, mock_DM, sh_wind, monkeypatch):
        def fake_calc_hourly_winds(raw_data):
            return []

        def fake_output_results(data):
            return None

        monkeypatch.setattr(sh_wind, '_calc_hourly_winds', fake_calc_hourly_winds)
        monkeypatch.setattr(sh_wind, 'output_results', fake_output_results)
        sh_wind.handle_msg('body')
        mock_DM.assert_called_once_with(
            namespace='ecget.get_data',
            name='wind',
            invoke_on_load=True,
            invoke_args=('body',),
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_get_data(self, mock_DM, sh_wind, monkeypatch):
        def fake_calc_hourly_winds(raw_data):
            return []

        def fake_output_results(data):
            return None

        monkeypatch.setattr(sh_wind, '_calc_hourly_winds', fake_calc_hourly_winds)
        monkeypatch.setattr(sh_wind, 'output_results', fake_output_results)
        sh_wind.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with(
            'avg_wnd_spd_10m_mt58-60', 'avg_wnd_dir_10m_mt58-60',
        )

    def test_calc_hourly_winds_timestamp(self, sh_wind):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 7, 10),
            'avg_wnd_spd_10m_mt58-60': {'value': 0},
            'avg_wnd_dir_10m_mt58-60': {'value': 0},
        }
        hourly_winds = sh_wind._calc_hourly_winds(raw_data)
        timestamp = hourly_winds[0][0]
        assert timestamp == arrow.get(2014, 2, 7, 10).to('America/Vancouver')

    def test_calc_hourly_winds_cross_wind(self, sh_wind):
        cross_strait_dir = math.degrees(sh_wind.STRAIT_HEADING) + 90
        raw_data = {
            'timestamp': arrow.get(2014, 2, 7, 10),
            'avg_wnd_spd_10m_mt58-60': {'value': 3.6},
            'avg_wnd_dir_10m_mt58-60': {'value': cross_strait_dir},
        }
        hourly_winds = sh_wind._calc_hourly_winds(raw_data)
        cross_wind = hourly_winds[0][1][0]
        expected = -1
        assert abs(cross_wind - expected) < 1e-4

    def test_calc_hourly_winds_along_wind(self, sh_wind):
        along_strait_dir = math.degrees(sh_wind.STRAIT_HEADING)
        raw_data = {
            'timestamp': arrow.get(2014, 2, 7, 10),
            'avg_wnd_spd_10m_mt58-60': {'value': 3.6},
            'avg_wnd_dir_10m_mt58-60': {'value': along_strait_dir},
        }
        hourly_winds = sh_wind._calc_hourly_winds(raw_data)
        along_wind = hourly_winds[0][1][1]
        expected = -1
        assert abs(along_wind - expected) < 1e-4


@pytest.mark.usefixture('yvr_cf')
class TestYVRCloudFraction(object):
    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_log_msg_body_to_debug(self, mock_DM, yvr_cf, monkeypatch):
        def fake_output_results(data):
            return None

        mock_DM().driver.get_data.return_value = {}
        monkeypatch.setattr(yvr_cf, 'output_results', fake_output_results)
        yvr_cf.log = mock.Mock()
        yvr_cf.handle_msg('body')
        yvr_cf.log.debug.assert_called_once_with('body')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_driver_mgr(self, mock_DM, yvr_cf):
        mock_DM.return_value.driver.get_data.return_value = {}
        yvr_cf.output_results = mock.Mock()
        yvr_cf.handle_msg('body')
        mock_DM.assert_called_once_with(
            namespace='ecget.get_data',
            name='weather',
            invoke_on_load=True,
            invoke_args=('body',),
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter(self, mock_DM, yvr_cf):
        mock_DM().driver.get_data.return_value = {}
        yvr_cf.output_results = mock.Mock()
        yvr_cf.handle_msg('body')
        assert mock_DM().driver.filter.called

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter_passes_msg(self, mock_DM, yvr_cf):
        mock_DM().driver.get_data.return_value = {}
        yvr_cf.output_results = mock.Mock()
        mock_DM().driver.filter.return_value = 'body'
        yvr_cf.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with(
            'tot_cld_amt', label_regexs=['cld_amt_code_[0-9]'],
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter_blocks_msg(self, mock_DM, yvr_cf):
        yvr_cf.output_results = mock.Mock()
        mock_DM().driver.filter.return_value = None
        yvr_cf.handle_msg('body')
        assert not mock_DM().driver.get_data.called

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_get_data(self, mock_DM, yvr_cf):
        mock_DM().driver.get_data.return_value = {}
        yvr_cf.output_results = mock.Mock()
        yvr_cf.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with(
            'tot_cld_amt', label_regexs=['cld_amt_code_[0-9]'],
        )

    def test_calc_cloud_fraction_no_timestamp(self, yvr_cf):
        raw_data = {
            'tot_cld_amt': {'value': '10'},
        }
        hourly_cf = yvr_cf._calc_hourly_cloud_fraction(raw_data)
        assert hourly_cf == []

    def test_calc_cloud_fraction_timestamp(self, yvr_cf):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 10, 18),
            'tot_cld_amt': {'value': '10'},
        }
        hourly_cf = yvr_cf._calc_hourly_cloud_fraction(raw_data)
        timestamp = hourly_cf[0][0]
        assert timestamp == arrow.get(2014, 2, 10, 18).to('America/Vancouver')

    def test_calc_cloud_fraction_tot_cld_amt(self, yvr_cf):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 10, 18),
            'tot_cld_amt': {'value': '42'},
        }
        hourly_cf = yvr_cf._calc_hourly_cloud_fraction(raw_data)
        cf = hourly_cf[0][1]
        assert cf == 4.2

    def test_calc_cloud_fraction_cld_amt_codes(self, yvr_cf):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 10, 18),
            'cld_amt_code_1': {'value': '33'},
            'cld_amt_code_2': {'value': '35'},
        }
        hourly_cf = yvr_cf._calc_hourly_cloud_fraction(raw_data)
        cf = hourly_cf[0][1]
        assert cf == 7.5


@pytest.mark.usefixture('yvr_air_temp')
class TestYVRAirTemperature(object):
    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_log_msg_body_to_debug(self, mock_DM, yvr_air_temp, monkeypatch):
        def fake_output_results(data):
            return None

        mock_DM().driver.get_data.return_value = {}
        monkeypatch.setattr(yvr_air_temp, 'output_results', fake_output_results)
        yvr_air_temp.log = mock.Mock()
        yvr_air_temp.handle_msg('body')
        yvr_air_temp.log.debug.assert_called_once_with('body')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_driver_mgr(self, mock_DM, yvr_air_temp):
        mock_DM.return_value.driver.get_data.return_value = {}
        yvr_air_temp.output_results = mock.Mock()
        yvr_air_temp.handle_msg('body')
        mock_DM.assert_called_once_with(
            namespace='ecget.get_data',
            name='weather',
            invoke_on_load=True,
            invoke_args=('body',),
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter(self, mock_DM, yvr_air_temp):
        mock_DM().driver.get_data.return_value = {}
        yvr_air_temp.output_results = mock.Mock()
        yvr_air_temp.handle_msg('body')
        assert mock_DM().driver.filter.called

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter_passes_msg(self, mock_DM, yvr_air_temp):
        mock_DM().driver.get_data.return_value = {}
        yvr_air_temp.output_results = mock.Mock()
        mock_DM().driver.filter.return_value = 'body'
        yvr_air_temp.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with('air_temp')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter_blocks_msg(self, mock_DM, yvr_air_temp):
        yvr_air_temp.output_results = mock.Mock()
        mock_DM().driver.filter.return_value = None
        yvr_air_temp.handle_msg('body')
        assert not mock_DM().driver.get_data.called

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_get_data(self, mock_DM, yvr_air_temp):
        mock_DM().driver.get_data.return_value = {}
        yvr_air_temp.output_results = mock.Mock()
        yvr_air_temp.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with('air_temp')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_processes_raw_data(self, mock_DM, yvr_air_temp):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 11, 11),
            'air_temp': {'value': '-3.10'},
        }
        mock_DM().driver.get_data.return_value = raw_data
        yvr_air_temp.output_results = mock.Mock()
        yvr_air_temp.handle_msg('body')
        yvr_air_temp.output_results.assert_called_once_with(
            [(arrow.get(2014, 2, 11, 11), -3.1)]
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_no_timestamp(self, mock_DM, yvr_air_temp):
        raw_data = {
            'air_temp': {'value': '-3.10'},
        }
        mock_DM().driver.get_data.return_value = raw_data
        yvr_air_temp.output_results = mock.Mock()
        yvr_air_temp.handle_msg('body')
        yvr_air_temp.output_results.assert_called_once_with([])

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_no_air_temp_value(self, mock_DM, yvr_air_temp):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 11, 15),
        }
        mock_DM().driver.get_data.return_value = raw_data
        yvr_air_temp.output_results = mock.Mock()
        yvr_air_temp.handle_msg('body')
        yvr_air_temp.output_results.assert_called_once_with([])


@pytest.mark.usefixture('yvr_rel_hum')
class TestYVRRelativeHumidity(object):
    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_log_msg_body_to_debug(self, mock_DM, yvr_rel_hum, monkeypatch):
        def fake_output_results(data):
            return None

        mock_DM().driver.get_data.return_value = {}
        monkeypatch.setattr(yvr_rel_hum, 'output_results', fake_output_results)
        yvr_rel_hum.log = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        yvr_rel_hum.log.debug.assert_called_once_with('body')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_driver_mgr(self, mock_DM, yvr_rel_hum):
        mock_DM.return_value.driver.get_data.return_value = {}
        yvr_rel_hum.output_results = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        mock_DM.assert_called_once_with(
            namespace='ecget.get_data',
            name='weather',
            invoke_on_load=True,
            invoke_args=('body',),
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter(self, mock_DM, yvr_rel_hum):
        mock_DM().driver.get_data.return_value = {}
        yvr_rel_hum.output_results = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        assert mock_DM().driver.filter.called

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter_passes_msg(self, mock_DM, yvr_rel_hum):
        mock_DM().driver.get_data.return_value = {}
        yvr_rel_hum.output_results = mock.Mock()
        mock_DM().driver.filter.return_value = 'body'
        yvr_rel_hum.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with('rel_hum')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_filter_blocks_msg(self, mock_DM, yvr_rel_hum):
        yvr_rel_hum.output_results = mock.Mock()
        mock_DM().driver.filter.return_value = None
        yvr_rel_hum.handle_msg('body')
        assert not mock_DM().driver.get_data.called

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_get_data(self, mock_DM, yvr_rel_hum):
        mock_DM().driver.get_data.return_value = {}
        yvr_rel_hum.output_results = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        mock_DM().driver.get_data.assert_called_once_with('rel_hum')

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_processes_raw_data(self, mock_DM, yvr_rel_hum):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 11, 13),
            'rel_hum': {'value': '83'},
        }
        mock_DM().driver.get_data.return_value = raw_data
        yvr_rel_hum.output_results = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        yvr_rel_hum.output_results.assert_called_once_with(
            [(arrow.get(2014, 2, 11, 13), 83)]
        )

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_no_timestamp(self, mock_DM, yvr_rel_hum):
        raw_data = {
            'rel_hum': {'value': '83'},
        }
        mock_DM().driver.get_data.return_value = raw_data
        yvr_rel_hum.output_results = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        yvr_rel_hum.output_results.assert_called_once_with([])

    @mock.patch('ecget.SOG_weather.stevedore.driver.DriverManager')
    def test_handle_msg_no_rel_hum_value(self, mock_DM, yvr_rel_hum):
        raw_data = {
            'timestamp': arrow.get(2014, 2, 11, 15),
        }
        mock_DM().driver.get_data.return_value = raw_data
        yvr_rel_hum.output_results = mock.Mock()
        yvr_rel_hum.handle_msg('body')
        yvr_rel_hum.output_results.assert_called_once_with([])
