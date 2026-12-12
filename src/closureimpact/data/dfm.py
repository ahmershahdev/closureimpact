from closureimpact.closures import Exchange

from ._csv import CSVVolumeLoader


class DFMLoader(CSVVolumeLoader):
    exchange = Exchange.DFM
    currency = "AED"
