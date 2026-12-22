# De dónde salió cada lista

Ninguna lista viene de pacientes ni de registros de personas. Son palabras sueltas, y ninguna decide por sí sola: solo suman o restan puntos (ver [docs/motor_de_nombres.md](../../../docs/motor_de_nombres.md)).

| Archivo | Palabras | De dónde salió |
|---|---|---|
| `comunes_es.txt` | 38.416 | Palabras frecuentes del español: [FrequencyWords](https://github.com/hermitdave/FrequencyWords) de Hermit Dave (2018), hecha con subtítulos de OpenSubtitles. Se quitaron nombres propios y palabras de otros idiomas; la lista en inglés del mismo sitio se usó solo para filtrar y no está aquí. **Licencia CC BY-SA 4.0**: esta versión modificada se comparte con la misma licencia |
| `cie10.txt` | 5.257 | Palabras sueltas de las descripciones de la [lista tabular CIE-10 del DEIS](https://deis.minsal.cl/centrofic/), Ministerio de Salud de Chile, versión de agosto de 2026. Sin códigos, sin epónimos y sin nombres de persona. No reproduce la clasificación. CIE-10 © OMS/OPS |
| `clinicas.txt` | 1.861 | Palabras corrientes de una ficha clínica y de la vida diaria en Chile, escritas de conocimiento general. Una parte la propuso un modelo local y se revisó a mano |
| `nombres.txt` | 4.204 | Nombres, apellidos y apodos que no significan otra cosa, escritos de conocimiento general: chilenos, mapuche, andinos, venezolanos, colombianos, haitianos y de otros orígenes. No se descargó ninguna base de nombres |
| `clases.json` | 51 listas cortas | Las 20 primeras salieron del prototipo que Cristian armó con Claude: roles, verbos, adjetivos, vocabulario clínico y 258 remedios. Después se ampliaron de conocimiento general: remedios (558), epónimos médicos (472), palabras que también son nombre (317), comunas y otros lugares, instituciones y siglas |

- **Vocabulario clínico del prototipo** (`nivel1_clinico`): palabras repetidas en las notas del paquete oficial ya selladas, en guías clínicas del MINSAL y en cinco artículos de Medwave.
- **Marcas de remedios:** pertenecen a sus dueños. Aquí sirven solo para no confundirlas con una persona.

Archivo de la CIE-10 que se usó, por si hay que repetirlo: `Lista tabular CIE-10 - agosto 2026.xlsx`, 445.670 bytes, sha256 `0d5e19d5d68856aee9379cc91ec16ac931cbfb60dcd06575dec5089cc0a5a75a`. No está en el repositorio.
