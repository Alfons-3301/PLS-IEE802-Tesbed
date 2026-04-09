#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: GC2025 PHYSEC DEMO
# Author: darius
# GNU Radio version: 3.10.10.0

from PyQt5 import Qt
from gnuradio import qtgui
import os
import sys
sys.path.append(os.environ.get('GRC_HIER_PATH', os.path.expanduser('~/.grc_gnuradio')))

from PyQt5 import QtCore
from PyQt5.QtCore import QObject, pyqtSlot
from WiFi_SYNC import WiFi_SYNC  # grc-generated hier_block
from gnuradio import blocks
from gnuradio import channels
from gnuradio.filter import firdes
from gnuradio import digital
from gnuradio import fft
from gnuradio.fft import window
from gnuradio import gr
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import gr, pdu
from polar_codec import polar_codec  # grc-generated hier_block
import foo
import globecom_demo_alpha_epy_block_0 as epy_block_0  # embedded python block
import globecom_demo_alpha_file_reconstructor_block_epy_0 as file_reconstructor_block_epy_0  # embedded python block
import globecom_demo_alpha_general_pdu_chunker_epy as general_pdu_chunker_epy  # embedded python block
import globecom_demo_alpha_general_pdu_chunker_epy_0 as general_pdu_chunker_epy_0  # embedded python block
import globecom_demo_alpha_general_pdu_collector_epy as general_pdu_collector_epy  # embedded python block
import globecom_demo_alpha_general_pdu_collector_epy_0 as general_pdu_collector_epy_0  # embedded python block
import globecom_demo_alpha_general_pdu_collector_epy_2 as general_pdu_collector_epy_2  # embedded python block
import globecom_demo_alpha_general_pdu_collector_epy_2_1 as general_pdu_collector_epy_2_1  # embedded python block
import globecom_demo_alpha_image_transmitter_block_epy as image_transmitter_block_epy  # embedded python block
import globecom_demo_alpha_image_viewer_epy_0 as image_viewer_epy_0  # embedded python block
import globecom_demo_alpha_pdu_chunker_epy as pdu_chunker_epy  # embedded python block
import globecom_demo_alpha_pdu_deinterleaver_epy_0 as pdu_deinterleaver_epy_0  # embedded python block
import globecom_demo_alpha_pdu_deinterleaver_epy_0_1 as pdu_deinterleaver_epy_0_1  # embedded python block
import globecom_demo_alpha_pdu_interleaver_epy as pdu_interleaver_epy  # embedded python block
import globecom_demo_alpha_pdu_interleaver_epy_0 as pdu_interleaver_epy_0  # embedded python block
import globecom_demo_alpha_pdu_to_file_finalize_epy as pdu_to_file_finalize_epy  # embedded python block
import globecom_demo_alpha_uhf_epy_block_1 as uhf_epy_block_1  # embedded python block
import ieee802_11
import sip



class globecom_demo_alpha(gr.top_block, Qt.QWidget):

    def __init__(self, chan_est=ieee802_11.LS, encoding_0=ieee802_11.Encoding.PHYSEC_QAM16_1_32, frequency=5.89e9, sensitivity=0.5):
        gr.top_block.__init__(self, "GC2025 PHYSEC DEMO", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("GC2025 PHYSEC DEMO")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("GNU Radio", "globecom_demo_alpha")

        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)

        ##################################################
        # Parameters
        ##################################################
        self.chan_est = chan_est
        self.encoding_0 = encoding_0
        self.frequency = frequency
        self.sensitivity = sensitivity

        ##################################################
        # Variables
        ##################################################
        self.ecc_rate = ecc_rate = 4/8
        self.window_size = window_size = 48
        self.uhf_info_bytes = uhf_info_bytes = 512*2
        self.tx_gain = tx_gain = 0.74
        self.toggle_uhf = toggle_uhf = 1
        self.sync_length = sync_length = 320
        self.samp_rate = samp_rate = 20e6
        self.rx_gain = rx_gain = 0.99
        self.pdu_length = pdu_length = (16384 - 26 - 8)
        self.out_buf_size = out_buf_size = 65281*8*4
        self.max_symbols = max_symbols = int(((16 + 8 * 16380 + 6) / 24) + 1)
        self.lo_offset = lo_offset = 0
        self.interval = interval = 300
        self.header_formatter = header_formatter = ieee802_11.signal_field()
        self.freq = freq = 5720000000.0
        self.ecc_blocklen_bytes = ecc_blocklen_bytes = 64
        self.cp_length = cp_length = 16
        self.bytes_to_transmit = bytes_to_transmit = int(256*256*3*1/ecc_rate)
        self.awgn_noise = awgn_noise = 0.2

        ##################################################
        # Blocks
        ##################################################

        # Create the options list
        self._toggle_uhf_options = [1, 0]
        # Create the labels list
        self._toggle_uhf_labels = ['on', 'off']
        # Create the combo box
        self._toggle_uhf_tool_bar = Qt.QToolBar(self)
        self._toggle_uhf_tool_bar.addWidget(Qt.QLabel("'toggle_uhf'" + ": "))
        self._toggle_uhf_combo_box = Qt.QComboBox()
        self._toggle_uhf_tool_bar.addWidget(self._toggle_uhf_combo_box)
        for _label in self._toggle_uhf_labels: self._toggle_uhf_combo_box.addItem(_label)
        self._toggle_uhf_callback = lambda i: Qt.QMetaObject.invokeMethod(self._toggle_uhf_combo_box, "setCurrentIndex", Qt.Q_ARG("int", self._toggle_uhf_options.index(i)))
        self._toggle_uhf_callback(self.toggle_uhf)
        self._toggle_uhf_combo_box.currentIndexChanged.connect(
            lambda i: self.set_toggle_uhf(self._toggle_uhf_options[i]))
        # Create the radio buttons
        self.top_layout.addWidget(self._toggle_uhf_tool_bar)
        # Create the options list
        self._samp_rate_options = [5000000.0, 10000000.0, 20000000.0]
        # Create the labels list
        self._samp_rate_labels = ['5 MHz', '10 MHz', '20 MHz']
        # Create the combo box
        self._samp_rate_tool_bar = Qt.QToolBar(self)
        self._samp_rate_tool_bar.addWidget(Qt.QLabel("'samp_rate'" + ": "))
        self._samp_rate_combo_box = Qt.QComboBox()
        self._samp_rate_tool_bar.addWidget(self._samp_rate_combo_box)
        for _label in self._samp_rate_labels: self._samp_rate_combo_box.addItem(_label)
        self._samp_rate_callback = lambda i: Qt.QMetaObject.invokeMethod(self._samp_rate_combo_box, "setCurrentIndex", Qt.Q_ARG("int", self._samp_rate_options.index(i)))
        self._samp_rate_callback(self.samp_rate)
        self._samp_rate_combo_box.currentIndexChanged.connect(
            lambda i: self.set_samp_rate(self._samp_rate_options[i]))
        # Create the radio buttons
        self.top_layout.addWidget(self._samp_rate_tool_bar)
        # Create the options list
        self._freq_options = [2412000000.0, 2417000000.0, 2422000000.0, 2427000000.0, 2432000000.0, 2437000000.0, 2442000000.0, 2447000000.0, 2452000000.0, 2457000000.0, 2462000000.0, 2467000000.0, 2472000000.0, 2484000000.0, 5170000000.0, 5180000000.0, 5190000000.0, 5200000000.0, 5210000000.0, 5220000000.0, 5230000000.0, 5240000000.0, 5250000000.0, 5260000000.0, 5270000000.0, 5280000000.0, 5290000000.0, 5300000000.0, 5310000000.0, 5320000000.0, 5500000000.0, 5510000000.0, 5520000000.0, 5530000000.0, 5540000000.0, 5550000000.0, 5560000000.0, 5570000000.0, 5580000000.0, 5590000000.0, 5600000000.0, 5610000000.0, 5620000000.0, 5630000000.0, 5640000000.0, 5660000000.0, 5670000000.0, 5680000000.0, 5690000000.0, 5700000000.0, 5710000000.0, 5720000000.0, 5745000000.0, 5755000000.0, 5765000000.0, 5775000000.0, 5785000000.0, 5795000000.0, 5805000000.0, 5825000000.0, 5860000000.0, 5870000000.0, 5880000000.0, 5890000000.0, 5900000000.0, 5910000000.0, 5920000000.0]
        # Create the labels list
        self._freq_labels = ['  1 | 2412.0 | 11g', '  2 | 2417.0 | 11g', '  3 | 2422.0 | 11g', '  4 | 2427.0 | 11g', '  5 | 2432.0 | 11g', '  6 | 2437.0 | 11g', '  7 | 2442.0 | 11g', '  8 | 2447.0 | 11g', '  9 | 2452.0 | 11g', ' 10 | 2457.0 | 11g', ' 11 | 2462.0 | 11g', ' 12 | 2467.0 | 11g', ' 13 | 2472.0 | 11g', ' 14 | 2484.0 | 11g', ' 34 | 5170.0 | 11a', ' 36 | 5180.0 | 11a', ' 38 | 5190.0 | 11a', ' 40 | 5200.0 | 11a', ' 42 | 5210.0 | 11a', ' 44 | 5220.0 | 11a', ' 46 | 5230.0 | 11a', ' 48 | 5240.0 | 11a', ' 50 | 5250.0 | 11a', ' 52 | 5260.0 | 11a', ' 54 | 5270.0 | 11a', ' 56 | 5280.0 | 11a', ' 58 | 5290.0 | 11a', ' 60 | 5300.0 | 11a', ' 62 | 5310.0 | 11a', ' 64 | 5320.0 | 11a', '100 | 5500.0 | 11a', '102 | 5510.0 | 11a', '104 | 5520.0 | 11a', '106 | 5530.0 | 11a', '108 | 5540.0 | 11a', '110 | 5550.0 | 11a', '112 | 5560.0 | 11a', '114 | 5570.0 | 11a', '116 | 5580.0 | 11a', '118 | 5590.0 | 11a', '120 | 5600.0 | 11a', '122 | 5610.0 | 11a', '124 | 5620.0 | 11a', '126 | 5630.0 | 11a', '128 | 5640.0 | 11a', '132 | 5660.0 | 11a', '134 | 5670.0 | 11a', '136 | 5680.0 | 11a', '138 | 5690.0 | 11a', '140 | 5700.0 | 11a', '142 | 5710.0 | 11a', '144 | 5720.0 | 11a', '149 | 5745.0 | 11a (SRD)', '151 | 5755.0 | 11a (SRD)', '153 | 5765.0 | 11a (SRD)', '155 | 5775.0 | 11a (SRD)', '157 | 5785.0 | 11a (SRD)', '159 | 5795.0 | 11a (SRD)', '161 | 5805.0 | 11a (SRD)', '165 | 5825.0 | 11a (SRD)', '172 | 5860.0 | 11p', '174 | 5870.0 | 11p', '176 | 5880.0 | 11p', '178 | 5890.0 | 11p', '180 | 5900.0 | 11p', '182 | 5910.0 | 11p', '184 | 5920.0 | 11p']
        # Create the combo box
        self._freq_tool_bar = Qt.QToolBar(self)
        self._freq_tool_bar.addWidget(Qt.QLabel("'freq'" + ": "))
        self._freq_combo_box = Qt.QComboBox()
        self._freq_tool_bar.addWidget(self._freq_combo_box)
        for _label in self._freq_labels: self._freq_combo_box.addItem(_label)
        self._freq_callback = lambda i: Qt.QMetaObject.invokeMethod(self._freq_combo_box, "setCurrentIndex", Qt.Q_ARG("int", self._freq_options.index(i)))
        self._freq_callback(self.freq)
        self._freq_combo_box.currentIndexChanged.connect(
            lambda i: self.set_freq(self._freq_options[i]))
        # Create the radio buttons
        self.top_layout.addWidget(self._freq_tool_bar)
        self._awgn_noise_range = qtgui.Range(0, 1.0, 0.01, 0.2, 200)
        self._awgn_noise_win = qtgui.RangeWidget(self._awgn_noise_range, self.set_awgn_noise, "awgn_noise", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._awgn_noise_win)
        self.uhf_epy_block_1 = uhf_epy_block_1.RandomMatrixHashing(k_bytes=uhf_info_bytes, q_bytes=uhf_info_bytes, enable=bool(toggle_uhf), deterministic=False, salt_bytes_hex="", debug=False)
        self._tx_gain_range = qtgui.Range(0, 1, 0.01, 0.74, 200)
        self._tx_gain_win = qtgui.RangeWidget(self._tx_gain_range, self.set_tx_gain, "'tx_gain'", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._tx_gain_win)
        self._rx_gain_range = qtgui.Range(0, 1, 0.01, 0.99, 200)
        self._rx_gain_win = qtgui.RangeWidget(self._rx_gain_range, self.set_rx_gain, "'rx_gain'", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._rx_gain_win)
        self.qtgui_const_sink_x_0 = qtgui.const_sink_c(
            5000, #size
            "", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_const_sink_x_0.set_update_time(0.50)
        self.qtgui_const_sink_x_0.set_y_axis((-2), 2)
        self.qtgui_const_sink_x_0.set_x_axis((-2), 2)
        self.qtgui_const_sink_x_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.qtgui_const_sink_x_0.enable_autoscale(False)
        self.qtgui_const_sink_x_0.enable_grid(False)
        self.qtgui_const_sink_x_0.enable_axis_labels(True)


        labels = ['', '', '', '', '',
            '', '', '', '', '']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "red", "red", "red",
            "red", "red", "red", "red", "red"]
        styles = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        markers = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_const_sink_x_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_const_sink_x_0.set_line_label(i, labels[i])
            self.qtgui_const_sink_x_0.set_line_width(i, widths[i])
            self.qtgui_const_sink_x_0.set_line_color(i, colors[i])
            self.qtgui_const_sink_x_0.set_line_style(i, styles[i])
            self.qtgui_const_sink_x_0.set_line_marker(i, markers[i])
            self.qtgui_const_sink_x_0.set_line_alpha(i, alphas[i])

        self._qtgui_const_sink_x_0_win = sip.wrapinstance(self.qtgui_const_sink_x_0.qwidget(), Qt.QWidget)
        self.top_layout.addWidget(self._qtgui_const_sink_x_0_win)
        self.polar_codec_0 = polar_codec(
            block_size=ecc_blocklen_bytes*8,
            frame_size=(int(ecc_blocklen_bytes*(ecc_rate))),
            puncpat='11',
            samp_rate=samp_rate,
        )
        self.physec_ieee802_11_mapper_0 = ieee802_11.physec_mapper(True)
        self.physec_ieee802_11_mac_debug_0 = ieee802_11.physec_mac_debug([0x23, 0x23, 0x23, 0x23, 0x23, 0x23], [0x42, 0x42, 0x42, 0x42, 0x42, 0x42], [0xff, 0xff, 0xff, 0xff, 0xff, 0xff])
        self.physec_ieee802_11_decode_mac_0 = ieee802_11.physec_decode_mac(True, True)
        self.physec_frame_equalizer_1 = ieee802_11.physec_frame_equalizer(ieee802_11.STA, freq, samp_rate, True, True, True)
        self.pdu_to_file_finalize_epy = pdu_to_file_finalize_epy.FileReceiverPdu(output_path='/home/darius/Research/physim-demo-gcbooth-priv/examples/tmp/test_img.bin', file_size_bytes=256*256*3, timeout_ms=3000, debug=False)
        self.pdu_pdu_to_tagged_stream_0 = pdu.pdu_to_tagged_stream(gr.types.complex_t, 'packet_len')
        self._pdu_length_range = qtgui.Range(0, 300000, 1, (16384 - 26 - 8), 200)
        self._pdu_length_win = qtgui.RangeWidget(self._pdu_length_range, self.set_pdu_length, "'pdu_length'", "eng_slider", int, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._pdu_length_win)
        self.pdu_interleaver_epy_0 = pdu_interleaver_epy_0.PduRandomBitInterleaverFast(seed=3141, debug=False)
        self.pdu_interleaver_epy = pdu_interleaver_epy.PduRandomBitInterleaverFast(seed=3141, debug=False)
        self.pdu_deinterleaver_epy_0_1 = pdu_deinterleaver_epy_0_1.PduRandomBitDeinterleaverFast(seed=3141, debug=True)
        self.pdu_deinterleaver_epy_0 = pdu_deinterleaver_epy_0.PduRandomBitDeinterleaverFast(seed=3141, debug=True)
        self.pdu_chunker_epy = pdu_chunker_epy.LargePduChunker(pdu_size_bytes=16200 - 26 - 256 - 28, pad_last_pdu=True, repeats_per_burst=2, inter_pdu_pause_ms=0, inter_repeat_pause_ms=0)
        # Create the options list
        self._lo_offset_options = [0, 6000000.0, 11000000.0]
        # Create the labels list
        self._lo_offset_labels = ['0', '6000000.0', '11000000.0']
        # Create the combo box
        self._lo_offset_tool_bar = Qt.QToolBar(self)
        self._lo_offset_tool_bar.addWidget(Qt.QLabel("'lo_offset'" + ": "))
        self._lo_offset_combo_box = Qt.QComboBox()
        self._lo_offset_tool_bar.addWidget(self._lo_offset_combo_box)
        for _label in self._lo_offset_labels: self._lo_offset_combo_box.addItem(_label)
        self._lo_offset_callback = lambda i: Qt.QMetaObject.invokeMethod(self._lo_offset_combo_box, "setCurrentIndex", Qt.Q_ARG("int", self._lo_offset_options.index(i)))
        self._lo_offset_callback(self.lo_offset)
        self._lo_offset_combo_box.currentIndexChanged.connect(
            lambda i: self.set_lo_offset(self._lo_offset_options[i]))
        # Create the radio buttons
        self.top_layout.addWidget(self._lo_offset_tool_bar)
        self._interval_range = qtgui.Range(10, 5000, 1, 300, 200)
        self._interval_win = qtgui.RangeWidget(self._interval_range, self.set_interval, "'interval'", "counter_slider", int, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._interval_win)
        self.image_viewer_epy_0 = image_viewer_epy_0.RawRgb255ViewerGtk(file_path='/home/darius/Research/physim-demo-gcbooth-priv/examples/tmp/test_img.bin', refresh_interval_ms=200, fit_to_window=True, window_title="Blub")
        self.image_transmitter_block_epy = image_transmitter_block_epy.CamToBinFileGtk(dims=[256, 256], image_dir="/home/darius/Dokumente/Research/MA/Code/example-images/", output_dir='/home/darius/Research/physim-demo-gcbooth-priv/examples/tmp/', filename='frame.bin', overwrite=True, emit_pdu_after_save=True, window_title="Capture Image", auto_send_random=False, auto_interval_s=90)
        self.ieee802_11_chunks_to_symbols_xx_0 = ieee802_11.chunks_to_symbols()
        self.ieee802_11_chunks_to_symbols_xx_0.set_min_output_buffer((max_symbols * 48 * 8))
        self.general_pdu_collector_epy_2_1 = general_pdu_collector_epy_2_1.PduCollector(target_len_bytes=bytes_to_transmit/(1/ecc_rate), debug=False)
        self.general_pdu_collector_epy_2 = general_pdu_collector_epy_2.PduCollector(target_len_bytes=bytes_to_transmit/(1/ecc_rate), debug=False)
        self.general_pdu_collector_epy_0 = general_pdu_collector_epy_0.PduCollector(target_len_bytes=bytes_to_transmit, debug=False)
        self.general_pdu_collector_epy = general_pdu_collector_epy.PduCollector(target_len_bytes=bytes_to_transmit, debug=False)
        self.general_pdu_chunker_epy_0 = general_pdu_chunker_epy_0.GeneralPduChunker(chunk_size_bytes=uhf_info_bytes, debug=False)
        self.general_pdu_chunker_epy = general_pdu_chunker_epy.GeneralPduChunker(chunk_size_bytes=uhf_info_bytes, debug=False)
        self.foo_packet_pad2_0 = foo.packet_pad2(True, False, 0.001, 32000, 32000)
        self.foo_packet_pad2_0.set_min_output_buffer(out_buf_size)
        self.file_reconstructor_block_epy_0 = file_reconstructor_block_epy_0.RxBlk(expected_file_size_bytes=bytes_to_transmit, pdu_size_bytes=16200 - 26 - 256 - 28, inactivity_timeout_ms=5000, write_output_path='/home/darius/Research/physim-demo-gcbooth-priv/examples/tmp/test.bin', continuous_mode=True, prefer_latest=True, force_header_len_bytes=24, fcs_bytes=0)
        self.fft_vxx_0_1 = fft.fft_vcc(64, True, window.rectangular(64), True, 1)
        self.fft_vxx_0_0 = fft.fft_vcc(64, False, tuple([1/52**.5] * 64), True, 1)
        self.fft_vxx_0_0.set_min_output_buffer((max_symbols * 48 * 8 * 10))
        self.epy_block_0 = epy_block_0.blk(log_dir='/home/darius/Dokumente/Research/MA/Code/physim-demo-gcbooth-priv/examples/tmp/gr_physec_logs', log_stem='physec', log_to_console=False)
        self.digital_packet_headergenerator_bb_0 = digital.packet_headergenerator_bb(header_formatter.formatter(), "packet_len")
        self.digital_ofdm_cyclic_prefixer_0_0 = digital.ofdm_cyclic_prefixer(
            64,
            64 + cp_length,
            4,
            "packet_len")
        self.digital_ofdm_cyclic_prefixer_0_0.set_min_output_buffer((max_symbols * 48 * 8 * 10))
        self.digital_ofdm_carrier_allocator_cvc_0_0_0 = digital.ofdm_carrier_allocator_cvc( 64, (list(range(-26, -21)) + list(range(-20, -7)) + list(range(-6, 0)) + list(range(1, 7)) + list(range(8, 21)) +list( range(22, 27)),), ((-21, -7, 7, 21), ), ((1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (1, 1, 1, -1), (1, 1, 1, -1), (1, 1, 1, -1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1), (-1, -1, -1, 1)), ((0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (-1.4719601443879746-1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, (1.4719601443879746+1.4719601443879746j), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (0, 0j, 0, 0j, 0, 0j, -1, 1j, -1, 1j, -1, 1j, -1, -1j, 1, 1j, 1, -1j, -1, 1j, 1, 1j, 1, 1j, 1, 1j, -1, (-0-1j), 1, -1j, -1, 1j, 0, -1j, 1, (-0-1j), 1, -1j, 1, 1j, -1, -1j, 1, (-0-1j), -1, 1j, 1, 1j, 1, 1j, 1, 1j, -1, -1j, 1, 1j, 1, -1j, -1, 0j, 0, 0j, 0, 0j), (0, 0, 0, 0, 0, 0, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1, 0, 1, -1, -1, 1, 1, -1, 1, -1, 1, -1, -1, -1, -1, -1, 1, 1, -1, -1, 1, -1, 1, -1, 1, 1, 1, 1, 0, 0, 0, 0, 0)), "packet_len", True)
        self.digital_ofdm_carrier_allocator_cvc_0_0_0.set_min_output_buffer((max_symbols * 48 * 8))
        self.digital_chunks_to_symbols_xx_0 = digital.chunks_to_symbols_bc([-1, 1], 1)
        self.digital_chunks_to_symbols_xx_0.set_min_output_buffer((max_symbols * 48 * 8 * 2))
        self.channels_selective_fading_model_0 = channels.selective_fading_model( 8, (1e-6), True, 2.25, 0, (0.0,0.6), (1,0.316), 8 )
        self.channels_fading_model_0 = channels.fading_model( 8, (10.0/samp_rate), False, 4.0, 0 )
        self.channels_channel_model_0 = channels.channel_model(
            noise_voltage=awgn_noise,
            frequency_offset=0.0,
            epsilon=1.0,
            taps=[1.0],
            noise_seed=0,
            block_tags=False)
        self.blocks_throttle2_0 = blocks.throttle( gr.sizeof_gr_complex*1, samp_rate, True, 0 if "auto" == "auto" else max( int(float(0.1) * samp_rate) if "auto" == "time" else int(0.1), 1) )
        self.blocks_tagged_stream_mux_0 = blocks.tagged_stream_mux(gr.sizeof_gr_complex*1, "packet_len", 1)
        self.blocks_tagged_stream_mux_0.set_min_output_buffer((max_symbols * 48 * 8))
        self.blocks_stream_to_vector_0 = blocks.stream_to_vector(gr.sizeof_gr_complex*1, 64)
        self.blocks_multiply_const_vxx_0 = blocks.multiply_const_cc(0.6)
        self.blocks_multiply_const_vxx_0.set_min_output_buffer(100000)
        self.WiFi_SYNC_0 = WiFi_SYNC(
            cp_length=16,
            sensitivity=sensitivity,
            sync_length=sync_length,
            window_size=window_size,
        )


        ##################################################
        # Connections
        ##################################################
        self.msg_connect((self.file_reconstructor_block_epy_0, 'out'), (self.general_pdu_collector_epy_0, 'in'))
        self.msg_connect((self.general_pdu_chunker_epy, 'out'), (self.uhf_epy_block_1, 'enc in'))
        self.msg_connect((self.general_pdu_chunker_epy_0, 'out'), (self.uhf_epy_block_1, 'dec in'))
        self.msg_connect((self.general_pdu_collector_epy, 'out'), (self.pdu_interleaver_epy, 'in'))
        self.msg_connect((self.general_pdu_collector_epy_0, 'out'), (self.pdu_deinterleaver_epy_0, 'in'))
        self.msg_connect((self.general_pdu_collector_epy_2, 'out'), (self.pdu_interleaver_epy_0, 'in'))
        self.msg_connect((self.general_pdu_collector_epy_2_1, 'out'), (self.pdu_deinterleaver_epy_0_1, 'in'))
        self.msg_connect((self.image_transmitter_block_epy, 'out'), (self.general_pdu_chunker_epy, 'in'))
        self.msg_connect((self.pdu_chunker_epy, 'out'), (self.physec_ieee802_11_mac_debug_0, 'app in'))
        self.msg_connect((self.pdu_chunker_epy, 'mac_ctrl'), (self.physec_ieee802_11_mac_debug_0, 'ctrl in'))
        self.msg_connect((self.pdu_deinterleaver_epy_0, 'out'), (self.polar_codec_0, 'dec_in'))
        self.msg_connect((self.pdu_deinterleaver_epy_0_1, 'out'), (self.general_pdu_chunker_epy_0, 'in'))
        self.msg_connect((self.pdu_interleaver_epy, 'out'), (self.pdu_chunker_epy, 'in'))
        self.msg_connect((self.pdu_interleaver_epy_0, 'out'), (self.polar_codec_0, 'enc_in'))
        self.msg_connect((self.physec_frame_equalizer_1, 'symbols'), (self.epy_block_0, 'symbols'))
        self.msg_connect((self.physec_frame_equalizer_1, 'symbols'), (self.pdu_pdu_to_tagged_stream_0, 'pdus'))
        self.msg_connect((self.physec_ieee802_11_decode_mac_0, 'out'), (self.file_reconstructor_block_epy_0, 'in'))
        self.msg_connect((self.physec_ieee802_11_mac_debug_0, 'phy out'), (self.physec_ieee802_11_mapper_0, 'in'))
        self.msg_connect((self.polar_codec_0, 'enc_out'), (self.general_pdu_collector_epy, 'in'))
        self.msg_connect((self.polar_codec_0, 'dec_out'), (self.general_pdu_collector_epy_2_1, 'in'))
        self.msg_connect((self.uhf_epy_block_1, 'enc out'), (self.general_pdu_collector_epy_2, 'in'))
        self.msg_connect((self.uhf_epy_block_1, 'dec out'), (self.pdu_to_file_finalize_epy, 'in'))
        self.connect((self.WiFi_SYNC_0, 0), (self.blocks_stream_to_vector_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.foo_packet_pad2_0, 0))
        self.connect((self.blocks_stream_to_vector_0, 0), (self.fft_vxx_0_1, 0))
        self.connect((self.blocks_tagged_stream_mux_0, 0), (self.digital_ofdm_carrier_allocator_cvc_0_0_0, 0))
        self.connect((self.blocks_throttle2_0, 0), (self.channels_channel_model_0, 0))
        self.connect((self.channels_channel_model_0, 0), (self.channels_selective_fading_model_0, 0))
        self.connect((self.channels_fading_model_0, 0), (self.blocks_throttle2_0, 0))
        self.connect((self.channels_selective_fading_model_0, 0), (self.WiFi_SYNC_0, 0))
        self.connect((self.digital_chunks_to_symbols_xx_0, 0), (self.blocks_tagged_stream_mux_0, 0))
        self.connect((self.digital_ofdm_carrier_allocator_cvc_0_0_0, 0), (self.fft_vxx_0_0, 0))
        self.connect((self.digital_ofdm_cyclic_prefixer_0_0, 0), (self.blocks_multiply_const_vxx_0, 0))
        self.connect((self.digital_packet_headergenerator_bb_0, 0), (self.digital_chunks_to_symbols_xx_0, 0))
        self.connect((self.fft_vxx_0_0, 0), (self.digital_ofdm_cyclic_prefixer_0_0, 0))
        self.connect((self.fft_vxx_0_1, 0), (self.physec_frame_equalizer_1, 0))
        self.connect((self.foo_packet_pad2_0, 0), (self.channels_fading_model_0, 0))
        self.connect((self.ieee802_11_chunks_to_symbols_xx_0, 0), (self.blocks_tagged_stream_mux_0, 1))
        self.connect((self.pdu_pdu_to_tagged_stream_0, 0), (self.qtgui_const_sink_x_0, 0))
        self.connect((self.physec_frame_equalizer_1, 0), (self.epy_block_0, 0))
        self.connect((self.physec_frame_equalizer_1, 0), (self.physec_ieee802_11_decode_mac_0, 0))
        self.connect((self.physec_ieee802_11_mapper_0, 0), (self.digital_packet_headergenerator_bb_0, 0))
        self.connect((self.physec_ieee802_11_mapper_0, 0), (self.ieee802_11_chunks_to_symbols_xx_0, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("GNU Radio", "globecom_demo_alpha")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_chan_est(self):
        return self.chan_est

    def set_chan_est(self, chan_est):
        self.chan_est = chan_est

    def get_encoding_0(self):
        return self.encoding_0

    def set_encoding_0(self, encoding_0):
        self.encoding_0 = encoding_0

    def get_frequency(self):
        return self.frequency

    def set_frequency(self, frequency):
        self.frequency = frequency

    def get_sensitivity(self):
        return self.sensitivity

    def set_sensitivity(self, sensitivity):
        self.sensitivity = sensitivity
        self.WiFi_SYNC_0.set_sensitivity(self.sensitivity)

    def get_ecc_rate(self):
        return self.ecc_rate

    def set_ecc_rate(self, ecc_rate):
        self.ecc_rate = ecc_rate
        self.set_bytes_to_transmit(int(256*256*3*1/self.ecc_rate))
        self.polar_codec_0.set_frame_size((int(self.ecc_blocklen_bytes*(self.ecc_rate))))

    def get_window_size(self):
        return self.window_size

    def set_window_size(self, window_size):
        self.window_size = window_size
        self.WiFi_SYNC_0.set_window_size(self.window_size)

    def get_uhf_info_bytes(self):
        return self.uhf_info_bytes

    def set_uhf_info_bytes(self, uhf_info_bytes):
        self.uhf_info_bytes = uhf_info_bytes

    def get_tx_gain(self):
        return self.tx_gain

    def set_tx_gain(self, tx_gain):
        self.tx_gain = tx_gain

    def get_toggle_uhf(self):
        return self.toggle_uhf

    def set_toggle_uhf(self, toggle_uhf):
        self.toggle_uhf = toggle_uhf
        self._toggle_uhf_callback(self.toggle_uhf)
        self.uhf_epy_block_1.enable = bool(self.toggle_uhf)

    def get_sync_length(self):
        return self.sync_length

    def set_sync_length(self, sync_length):
        self.sync_length = sync_length
        self.WiFi_SYNC_0.set_sync_length(self.sync_length)

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self._samp_rate_callback(self.samp_rate)
        self.blocks_throttle2_0.set_sample_rate(self.samp_rate)
        self.channels_fading_model_0.set_fDTs((10.0/self.samp_rate))
        self.physec_frame_equalizer_1.set_bandwidth(self.samp_rate)
        self.polar_codec_0.set_samp_rate(self.samp_rate)

    def get_rx_gain(self):
        return self.rx_gain

    def set_rx_gain(self, rx_gain):
        self.rx_gain = rx_gain

    def get_pdu_length(self):
        return self.pdu_length

    def set_pdu_length(self, pdu_length):
        self.pdu_length = pdu_length

    def get_out_buf_size(self):
        return self.out_buf_size

    def set_out_buf_size(self, out_buf_size):
        self.out_buf_size = out_buf_size

    def get_max_symbols(self):
        return self.max_symbols

    def set_max_symbols(self, max_symbols):
        self.max_symbols = max_symbols

    def get_lo_offset(self):
        return self.lo_offset

    def set_lo_offset(self, lo_offset):
        self.lo_offset = lo_offset
        self._lo_offset_callback(self.lo_offset)

    def get_interval(self):
        return self.interval

    def set_interval(self, interval):
        self.interval = interval

    def get_header_formatter(self):
        return self.header_formatter

    def set_header_formatter(self, header_formatter):
        self.header_formatter = header_formatter

    def get_freq(self):
        return self.freq

    def set_freq(self, freq):
        self.freq = freq
        self._freq_callback(self.freq)
        self.physec_frame_equalizer_1.set_frequency(self.freq)

    def get_ecc_blocklen_bytes(self):
        return self.ecc_blocklen_bytes

    def set_ecc_blocklen_bytes(self, ecc_blocklen_bytes):
        self.ecc_blocklen_bytes = ecc_blocklen_bytes
        self.polar_codec_0.set_block_size(self.ecc_blocklen_bytes*8)
        self.polar_codec_0.set_frame_size((int(self.ecc_blocklen_bytes*(self.ecc_rate))))

    def get_cp_length(self):
        return self.cp_length

    def set_cp_length(self, cp_length):
        self.cp_length = cp_length

    def get_bytes_to_transmit(self):
        return self.bytes_to_transmit

    def set_bytes_to_transmit(self, bytes_to_transmit):
        self.bytes_to_transmit = bytes_to_transmit

    def get_awgn_noise(self):
        return self.awgn_noise

    def set_awgn_noise(self, awgn_noise):
        self.awgn_noise = awgn_noise
        self.channels_channel_model_0.set_noise_voltage(self.awgn_noise)



def argument_parser():
    parser = ArgumentParser()
    parser.add_argument(
        "--frequency", dest="frequency", type=eng_float, default=eng_notation.num_to_str(float(5.89e9)),
        help="Set frequency [default=%(default)r]")
    parser.add_argument(
        "--sensitivity", dest="sensitivity", type=eng_float, default=eng_notation.num_to_str(float(0.5)),
        help="Set sensitivity [default=%(default)r]")
    return parser


def main(top_block_cls=globecom_demo_alpha, options=None):
    if options is None:
        options = argument_parser().parse_args()

    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls(frequency=options.frequency, sensitivity=options.sensitivity)

    tb.start()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()
