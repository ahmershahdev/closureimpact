from closureimpact.closures import Exchange

from ._csv import CSVVolumeLoader


class TadawulLoader(CSVVolumeLoader):
    exchange = Exchange.TADAWUL
    currency = "SAR"
