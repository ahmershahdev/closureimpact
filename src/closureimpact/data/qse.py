from closureimpact.closures import Exchange
from closureimpact.data._csv import CSVVolumeLoader


class QSELoader(CSVVolumeLoader):
    exchange = Exchange.QSE
    currency = "QAR"
