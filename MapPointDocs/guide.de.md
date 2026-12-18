# Deutsch · MapPoint 2.5.7 Handbuch

MapPoint zeichnet die Konturen farbiger Flächen nach und exportiert ihre Koordinaten. Die Verarbeitung erfolgt lokal. Nach der Installation können Sie offline arbeiten.

## 1. Installation unter Windows

**Windows-ZIP** — das ganze Archiv entpacken und **MapPoint.exe** öffnen. Den Ordner _internal neben der EXE lassen. Python ist enthalten. Die folgenden Schritte gelten für den Quellcode.

Installieren Sie Python 3.12 oder 3.13 (64 Bit). Entpacken Sie das Archiv in einen neuen Ordner und öffnen Sie **Start MapPoint.cmd** per Doppelklick. Beim ersten Start ist eine Internetverbindung erforderlich. Für die manuelle Einrichtung öffnen Sie PowerShell im Ordner mit main.py.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Verwenden Sie später dieselbe Startdatei. Falls py fehlt, ersetzen Sie py -3 durch python. Eine Aktivierung ist nicht erforderlich. Beheben Sie Fehler des ersten Befehls, bevor Sie fortfahren.

## 2. Erstes Gebiet auswählen

Beim ersten Start nach dem Update ist Englisch eingestellt. Wählen Sie oben English, RU oder Deutsch. Ihre Wahl wird gespeichert. F1 öffnet die Kurzanleitung. Klicken Sie auf „Bild öffnen“. Beginnen Sie mit einer klaren PNG-Karte. Weitere Formate sind JPG, WebP, BMP, TIFF und SVG. Der SVG-Import benötigt CairoSVG und die native Cairo-Bibliothek. Falls der Import fehlschlägt, verwenden Sie eine PNG-Kopie. Der SVG-Export funktioniert ohne Cairo.

- **Alle Gebiete · Karte**. Klicken Sie auf „Gebiete erkennen“. Warten Sie auf das Ergebnis und klicken Sie in ein Gebiet. „Farben“ bestimmt die Größe der Palette. Erhöhen Sie den Wert, wenn ähnliche Farbflächen verschmelzen. „Größe (px)“ begrenzt die längere Seite der Arbeitskopie. Bei dünnen Grenzen versuchen Sie 2400 statt 1600.
- **Farbe · Klick**. Klicken Sie direkt in eine Farbfläche. MapPoint wählt die zusammenhängende Fläche um den Punkt aus. Beginnen Sie mit einem RGB-Abstand von 36. Verringern Sie ihn, wenn Nachbarfarben einbezogen werden. Erhöhen Sie ihn, wenn die Fläche zerfällt.
- **Schraffur**. Klicken Sie in eine Gruppe gleichartiger Striche. „Lücken“ steuert, wie benachbarte Teile verbunden werden.

## 3. Beschriftungen und Grenzen

Lassen Sie „Text ignorieren“ und „Schwarze Grenzen“ aktiviert. Prüfen Sie die rosa Bereiche der „Textmaske“. Erhöhen Sie bei großen Beschriftungen die „Zeichenfläche“. Deaktivieren Sie „Einzelbuchstaben“, wenn kurze Linien verschwinden. Bei körnigen JPEGs hilft „Foto / Scan mit Rauschen“. Die Glättung kann Details entfernen.

**Schwarz ausschließen** trennt Gebiete, ohne die Grenzlinien als eigene Flächen zu exportieren. Deaktivieren Sie die Option für schwarze Flächen. Klicken Sie danach auf „Gebiete erkennen“. „Reparatur“ 1 oder 2 schließt kleine Lücken. Stellen Sie wieder 0 ein, falls benötigte Öffnungen verschwinden. Wiederholen Sie die Analyse oder klicken Sie erneut. Prüfen Sie komplexe Beschriftungen und kleine Enklaven von Hand.

## 4. Punkte und Koordinaten bearbeiten

Linksklick wählt ein Gebiet aus. Umschalt + Klick fügt ein Gebiet hinzu. Vereinen Sie Gebiete vor dem Verschieben der Punkte. Aktivieren Sie „Punkte“ und „SVG-Ebene“. Halten Sie Strg gedrückt und ziehen Sie einen Eckpunkt mit der linken Maustaste. Strg + Z macht eine Änderung rückgängig. Das Mausrad zoomt. Ziehen mit der rechten Maustaste verschiebt die Karte. Ein rechter Doppelklick setzt die Ansicht zurück.

Eine kleinere „Toleranz“ erhält mehr Punkte. Erhöhen Sie in den Klickmodi „Nur Eckpunkte“ von null auf einen größeren Wert. „Max. Abstand“ 20 teilt Geraden in Abschnitte von höchstens 20 Originalpixeln. Wählen Sie das Gebiet erneut aus.

Der Ursprung liegt oben links. X wächst nach rechts, Y nach unten. Für die Exportkoordinaten gilt x′ = x × Faktor + X, entsprechend für Y. Geben Sie bei X den Wert −100 ein, um horizontal 100 abzuziehen. Die Karte bleibt an ihrer Position.

## 5. Arbeit speichern

Wählen Sie rechts „Kontur (Eckpunkte)“ oder „Pixel (ganzes Gebiet)“ und anschließend das Format. Das Verschieben der Eckpunkte ändert die Kontur. Die Pixelmaske bleibt unverändert. „Koordinaten kopieren“ übernimmt auch bei gekürzter Vorschau alle Punkte. Mit „Zur Liste“ sammeln Sie mehrere Datensätze. Kopieren Sie die Liste vor dem Schließen.

Die oberen Schaltflächen für SVG, JSON und HTML exportieren die berechneten Konturen. Bei „Alle Gebiete · Karte“ sind dies alle erkannten Gebiete. Bei aktiver Auswahl exportiert JS nur das ausgewählte Gebiet. JSON speichert die Ringe von Inseln und Aussparungen getrennt. HTML dient der Offline-Ansicht und stellt die Bearbeitungssitzung nicht wieder her. Speichern Sie vor einer neuen Analyse, einem Bildwechsel oder dem Beenden.
