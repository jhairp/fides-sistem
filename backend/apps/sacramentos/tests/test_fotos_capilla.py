"""Fotos de capillas: subida solo de imágenes, permisos, baja lógica y lectura pública. Base temporal de tests."""
from datetime import time
from io import BytesIO
from unittest import TestCase as UnitTestCase

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.liturgia.domain.publico import horas_de_misa
from apps.sacramentos.adapters.secondary.fotos import MAX_FOTOS
from apps.sacramentos.models import CapillaFotoModel, CapillaModel, ParroquiaModel
from apps.sacramentos.tests.test_permisos_institucion import usuario


def imagen(nombre='foto.png', formato='PNG', tamano=(40, 30), modo='RGB', **extra):
    b = BytesIO()
    Image.new(modo, tamano).save(b, formato, **extra)
    return SimpleUploadedFile(nombre, b.getvalue(), content_type=f'image/{formato.lower()}')


class HorasDeMisaTests(UnitTestCase):
    def test_horas_en_punto_sin_descansos_ni_ocasionales(self):
        dias = horas_de_misa([
            (0, time(10), time(13), 'ATENCION'), (0, time(19), time(20), 'OCASIONAL'),
            (1, time(8, 30), time(14, 30), 'ATENCION'), (1, time(12), time(13), 'DESCANSO'),
        ])
        self.assertEqual(dias[0], ['10:00', '11:00', '12:00'])
        self.assertEqual(dias[1], ['09:00', '10:00', '11:00', '13:00'])
        self.assertEqual(dias[6], [])


class FotosCapillaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        p = ParroquiaModel.objects.create(nombre='P', diocesis='D')
        datos = dict(parroquia=p, whatsapp='59171234567', telefono='2222222', direccion='AV. X')
        cls.capilla = CapillaModel.objects.create(nombre='C1', **datos)
        cls.otra = CapillaModel.objects.create(nombre='C2', **datos)
        cls.rector = usuario('rector', 'RECTOR', cls.capilla)
        cls.secretario = usuario('secretario', 'SECRETARIO', cls.capilla)

    def setUp(self):
        cache.clear()
        self.url = f'/api/sacramentos/capillas/{self.capilla.id}/fotos/'

    def subir(self, archivo=None, url=None):
        return self.client.post(url or self.url, {'imagen': archivo or imagen()}, format='multipart')

    def test_permisos(self):
        self.assertEqual(self.subir().status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.secretario)
        self.assertEqual(self.subir().status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.rector)
        self.assertEqual(self.subir(url=f'/api/sacramentos/capillas/{self.otra.id}/fotos/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(CapillaFotoModel.objects.count(), 0)

    def test_subir_ver_sin_sesion_y_quitar(self):
        self.client.force_authenticate(self.rector)
        exif = Image.Exif()
        exif[0x010F] = 'MARCA-CELULAR'
        r = self.subir(imagen('a.jpg', 'JPEG', (4000, 1000), exif=exif))
        self.assertEqual(r.status_code, status.HTTP_201_CREATED, r.data)
        foto = r.data['id']
        self.assertEqual(self.client.get(f'/api/sacramentos/capillas/{self.capilla.id}/').data['fotos'], [foto])

        self.client.force_authenticate(None)
        publica = next(c for c in self.client.get('/api/liturgia/publico/capillas/').data if c['nombre'] == 'C1')
        self.assertEqual((publica['fotos'], publica['parroquia_nombre'], len(publica['horas_misa'])), ([foto], 'P', 7))
        archivo = self.client.get(f'/api/sacramentos/fotos-capilla/{foto}/')
        self.assertEqual((archivo.status_code, archivo['Content-Type']), (status.HTTP_200_OK, 'image/jpeg'))
        self.assertNotIn(b'MARCA-CELULAR', archivo.content)  # sin metadatos del celular
        self.assertEqual(Image.open(BytesIO(archivo.content)).size, (1920, 480))
        self.assertEqual(self.client.delete(f'{self.url}{foto}/').status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(self.rector)
        self.assertEqual(self.client.delete(f'{self.url}{foto}/').status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(CapillaFotoModel.objects.get(id=foto).estado, 'INACTIVA')  # nunca se borra la fila
        self.assertEqual(self.client.get(f'/api/sacramentos/fotos-capilla/{foto}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f'/api/sacramentos/capillas/{self.capilla.id}/').data['fotos'], [])

    def test_solo_imagenes(self):
        self.client.force_authenticate(self.rector)
        svg = SimpleUploadedFile('a.png', b'<svg xmlns="http://www.w3.org/2000/svg"/>', content_type='image/png')
        pdf = SimpleUploadedFile('a.jpg', b'%PDF-1.4 no es una imagen', content_type='image/jpeg')
        cortada = SimpleUploadedFile('b.png', imagen(tamano=(300, 300)).read()[:90], content_type='image/png')
        for malo in (svg, pdf, cortada, imagen('a.gif', 'GIF')):
            r = self.subir(malo)
            self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, malo.name)
            self.assertIn('imagen', r.data)
        self.assertEqual(self.client.post(self.url, {}, format='multipart').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.subir(imagen(modo='RGBA')).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.subir(imagen('a.webp', 'WEBP')).status_code, status.HTTP_201_CREATED)

    def test_maximo_por_capilla(self):
        CapillaFotoModel.objects.bulk_create(CapillaFotoModel(capilla=self.capilla, imagen=b'x') for _ in range(MAX_FOTOS))
        self.client.force_authenticate(self.rector)
        self.assertEqual(self.subir().status_code, status.HTTP_400_BAD_REQUEST)
