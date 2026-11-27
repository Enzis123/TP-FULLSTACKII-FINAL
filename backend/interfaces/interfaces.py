from abc import ABC, abstractmethod


class IDesarrolladoras(ABC):
    @abstractmethod
    def listar(self, nombre): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass

    @abstractmethod
    def juegos(self, id): pass


class IConsolas(ABC):
    @abstractmethod
    def listar(self, nombre): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass

    @abstractmethod
    def juegos(self, id): pass


class IGeneros(ABC):
    @abstractmethod
    def listar(self, nombre): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass

    @abstractmethod
    def juegos(self, id): pass


class IJuegos(ABC):
    @abstractmethod
    def listar(self, titulo, genero_id, consola_id, desarrolladora_id, año_desde, año_hasta, clasificacion_edad): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass

    @abstractmethod
    def ficha(self, id): pass

    @abstractmethod
    def consolas(self, id): pass

    @abstractmethod
    def generos(self, id): pass

    @abstractmethod
    def ejemplares(self, id): pass


class IEjemplares(ABC):
    @abstractmethod
    def listar(self, juego_id, consola_id, estado_conservacion, disponible): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass


class ISocios(ABC):
    @abstractmethod
    def listar(self, nombre, activo): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass

    @abstractmethod
    def historial(self, id): pass


class IPrestamos(ABC):
    @abstractmethod
    def listar(self, socio_id, ejemplar_id, estado): pass

    @abstractmethod
    def buscar(self, id): pass

    @abstractmethod
    def crear(self, datos): pass

    @abstractmethod
    def editar(self, id, datos): pass

    @abstractmethod
    def borrar(self, id): pass

    @abstractmethod
    def devolver(self, id): pass

    @abstractmethod
    def vencidos(self): pass

    @abstractmethod
    def historial_de_socio(self, socio_id): pass
