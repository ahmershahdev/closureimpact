from closureimpact.closures import Exchange

from ._csv import CSVVolumeLoader
from .dfm import DFMLoader
from .psx import PSXLoader
from .qse import QSELoader
from .tadawul import TadawulLoader

_LOADERS = {
    Exchange.DFM: DFMLoader,
    Exchange.PSX: PSXLoader,
    Exchange.QSE: QSELoader,
    Exchange.TADAWUL: TadawulLoader,
}


def loader_for(exchange: Exchange) -> CSVVolumeLoader:
    return _LOADERS[exchange]()
