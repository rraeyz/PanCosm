"""The Light curves page: the period, frequency and variable-search tabs together (O-C has its own window)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QTabWidget,
)

from .occultation_tab import OccultationTab
from .period_page import PeriodPage


class LightCurvePage(QTabWidget):
    """Light curves: period search, frequency analysis, variable star search, occultation timing and the times of all
    eclipses (OC-3) and the time–frequency map (PER-9) as tabs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.period_page = PeriodPage(self)
        from . import varfind_export
        from .frequency_page import FrequencyPage
        from .varfind_page import VarFindPage

        self.frequency_page = FrequencyPage(self.period_page, self)
        self.varfind_page = VarFindPage(self)
        varfind_export.attach(self.varfind_page)
        self.addTab(self.period_page, self.tr("Period search"))
        self.addTab(self.frequency_page, self.tr("Frequency analysis"))
        self.addTab(self.varfind_page, self.tr("Variable star search"))
        from .period_many import ManyStarsTab

        self.many_stars = ManyStarsTab(self.period_page, self)
        self.addTab(self.many_stars, self.tr("Many stars"))
        self.occultation_tab = OccultationTab(self)
        self.addTab(self.occultation_tab, self.tr("Occultation"))
        from .eclipse_times_tab import EclipseTimesTab

        self.eclipse_times_tab = EclipseTimesTab(self.period_page, self)
        self.addTab(self.eclipse_times_tab, self.tr("Eclipse times"))
        from .timefreq_tab import TimeFreqTab

        self.timefreq_tab = TimeFreqTab(self.period_page, self)
        self.addTab(self.timefreq_tab, self.tr("Time–frequency"))
        # seven jobs do not fit a narrow window in German or Spanish: shorten the names (each in full as its tooltip and
        # on the toolbar's job switch) rather than show the tab bar's tiny scroll arrows
        self.setUsesScrollButtons(False)
        self.tabBar().setElideMode(Qt.ElideRight)
        for i in range(self.count()):
            self.setTabToolTip(i, self.tabText(i))
