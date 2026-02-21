from __future__ import annotations

import threading
from urllib.parse import parse_qs, urlparse

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
    QStyle,
)

from src.core.config import OUTPUT_DIR, save_output_dir
from src.services.downloader import DownloadOptions, MediaInfo, PlaylistItem, YtDlpDownloader
from src.utils.validators import is_valid_url


class MainWindow(QMainWindow):
    status_signal = Signal(str)
    probe_success_signal = Signal(object, object, bool)
    probe_error_signal = Signal(str)
    probe_timeout_signal = Signal()
    download_error_signal = Signal(str)
    download_finished_signal = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("File Downloader")
        self.resize(1120, 760)
        self.setMinimumSize(980, 700)

        self._is_busy = False
        self._suppress_invalidation = False
        self._validated_media: MediaInfo | None = None
        self._playlist_items: list[PlaylistItem] = []
        self._has_playlist_context = False

        self._build_ui()
        self._bind_signals()

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)

        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(14, 14, 14, 14)
        root_layout.setSpacing(12)

        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar_layout = QHBoxLayout(topbar)
        topbar_layout.setContentsMargins(10, 10, 10, 10)
        topbar_layout.setSpacing(12)

        title = QLabel("File Downloader")
        title.setObjectName("TopBarTitle")
        topbar_layout.addWidget(title)
        topbar_layout.addStretch(1)

        self.validate_button = QPushButton("Validar URL")
        self.download_button = QPushButton("Baixar")
        self.download_button.setEnabled(False)
        topbar_layout.addWidget(self.validate_button)
        topbar_layout.addWidget(self.download_button)

        root_layout.addWidget(topbar)

        body = QFrame()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(12)

        nav_frame = QFrame()
        nav_frame.setObjectName("Sidebar")
        nav_frame.setMinimumWidth(220)
        nav_frame.setMaximumWidth(260)
        nav_layout = QVBoxLayout(nav_frame)
        nav_layout.setContentsMargins(8, 8, 8, 8)
        nav_layout.setSpacing(10)

        nav_title = QLabel("Secoes")
        nav_title.setObjectName("SidebarTitle")
        nav_layout.addWidget(nav_title)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("SidebarList")
        self.nav_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.nav_list.setSelectionMode(QListWidget.SingleSelection)
        self.nav_list.setSpacing(2)
        self._add_nav_item("Fonte", QStyle.SP_FileIcon)
        self._add_nav_item("Playlist", QStyle.SP_DirIcon)
        self._add_nav_item("Resumo", QStyle.SP_FileDialogInfoView)
        self._add_nav_item("Sobre", QStyle.SP_MessageBoxInformation)
        self.nav_list.setCurrentRow(0)
        nav_layout.addWidget(self.nav_list, 1)

        self.status_label = QLabel("Pronto.")
        self.status_label.setObjectName("StatusBadge")
        self.status_label.setWordWrap(True)
        nav_layout.addWidget(self.status_label)

        body_layout.addWidget(nav_frame)

        content_frame = QFrame()
        content_frame.setObjectName("ContentPane")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)

        header_text = QLabel("Fluxo: 1) Fonte  2) Validar URL  3) Playlist  4) Baixar")
        header_text.setObjectName("FlowLabel")
        content_layout.addWidget(header_text)

        self.pages = QStackedWidget()
        content_layout.addWidget(self.pages, 1)

        self.pages.addWidget(self._build_source_page())
        self.pages.addWidget(self._build_playlist_page())
        self.pages.addWidget(self._build_summary_page())
        self.pages.addWidget(self._build_about_page())

        body_layout.addWidget(content_frame, 1)
        root_layout.addWidget(body, 1)

        self._set_playlist_mode_enabled(False)
        self._set_playlist_selection_enabled(False)

    def _build_source_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        url_label = QLabel("URL do video/audio")
        url_label.setObjectName("FieldLabel")
        layout.addWidget(url_label)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Cole aqui a URL do video ou playlist")
        layout.addWidget(self.url_input)

        output_label = QLabel("Pasta de destino")
        output_label.setObjectName("FieldLabel")
        layout.addWidget(output_label)
        output_row = QHBoxLayout()
        output_row.setSpacing(8)
        self.output_input = QLineEdit(str(OUTPUT_DIR))
        self.choose_output_button = QPushButton("Escolher")
        output_row.addWidget(self.output_input, 1)
        output_row.addWidget(self.choose_output_button)
        layout.addLayout(output_row)

        self.audio_only_checkbox = QCheckBox("Extrair apenas audio")
        layout.addWidget(self.audio_only_checkbox)

        layout.addStretch(1)
        return page

    def _build_playlist_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        mode_row = QHBoxLayout()
        self.single_item_radio = QRadioButton("Apenas item principal")
        self.select_items_radio = QRadioButton("Selecionar itens da lista")
        self.single_item_radio.setChecked(True)
        self.playlist_mode_group = QButtonGroup(self)
        self.playlist_mode_group.addButton(self.single_item_radio)
        self.playlist_mode_group.addButton(self.select_items_radio)
        mode_row.addWidget(self.single_item_radio)
        mode_row.addWidget(self.select_items_radio)
        mode_row.addStretch(1)
        layout.addLayout(mode_row)

        self.playlist_filter_input = QLineEdit()
        self.playlist_filter_input.setPlaceholderText("Filtrar playlist por titulo...")
        layout.addWidget(self.playlist_filter_input)

        self.playlist_total_label = QLabel("Total de itens: 0 | Selecionados: 0")
        self.playlist_total_label.setObjectName("MetaLabel")
        layout.addWidget(self.playlist_total_label)

        self.items_list = QListWidget()
        self.items_list.setObjectName("PlaylistList")
        self.items_list.setSelectionMode(QListWidget.NoSelection)
        self.items_list.setAlternatingRowColors(False)
        self.items_list.setWordWrap(True)
        self.items_list.setTextElideMode(Qt.ElideRight)
        self.items_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.items_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.items_list.setSpacing(6)
        layout.addWidget(self.items_list, 1)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.select_all_button = QPushButton("Selecionar todos")
        self.clear_selection_button = QPushButton("Limpar selecao")
        buttons.addWidget(self.select_all_button)
        buttons.addWidget(self.clear_selection_button)
        layout.addLayout(buttons)

        return page

    def _build_summary_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.media_info_text = QTextEdit()
        self.media_info_text.setReadOnly(True)
        self.media_info_text.setPlainText("Nenhuma midia validada ainda.")
        layout.addWidget(self.media_info_text, 1)

        self.warning_label = QLabel("")
        self.warning_label.setObjectName("WarningBanner")
        self.warning_label.setWordWrap(True)
        self.warning_label.setVisible(False)
        layout.addWidget(self.warning_label)

        return page

    def _build_about_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        about_text = QTextBrowser()
        about_text.setHtml(
            """
            <h2>Sobre o File Downloader</h2>
            <p>
              Aplicativo desktop para baixar conteudo de video/audio com interface grafica.
            </p>
            <hr />
            <h3>Autor</h3>
            <p><b>Jairo Abreu</b><br />
            Email: <a href=\"mailto:jairoabreeu@gmail.com\">jairoabreeu@gmail.com</a><br />
            GitHub: <a href=\"https://github.com/jairo-ab\">github.com/jairo-ab</a></p>
            <h3>Licenca</h3>
            <p>
              Este projeto e <b>totalmente gratuito</b> para uso.
            </p>
            <h3>Tecnologias utilizadas</h3>
            <ul>
              <li>Python 3</li>
              <li>PySide6 (interface grafica)</li>
              <li>yt-dlp (download e extracao de metadados)</li>
              <li>threading (tarefas em background)</li>
              <li>PyInstaller (geracao de executavel .exe)</li>
            </ul>
            <h3>Observacao</h3>
            <p>
              Para conversao para MP3, recomenda-se instalar ffmpeg no sistema.
            </p>
            """
        )
        about_text.setOpenExternalLinks(True)
        layout.addWidget(about_text, 1)

        return page

    def _add_nav_item(self, text: str, icon_style: QStyle.StandardPixmap) -> None:
        self.nav_list.addItem(QListWidgetItem(self.style().standardIcon(icon_style), text))

    def _bind_signals(self) -> None:
        self.url_input.textChanged.connect(self._invalidate_validation)
        self.output_input.textChanged.connect(self._invalidate_validation)
        self.audio_only_checkbox.toggled.connect(self._invalidate_validation)
        self.single_item_radio.toggled.connect(self._on_playlist_mode_change)
        self.select_items_radio.toggled.connect(self._on_playlist_mode_change)

        self.choose_output_button.clicked.connect(self._choose_output)
        self.validate_button.clicked.connect(self._start_probe)
        self.download_button.clicked.connect(self._start_download)
        self.select_all_button.clicked.connect(self._select_all_items)
        self.clear_selection_button.clicked.connect(self._clear_item_selection)
        self.items_list.itemChanged.connect(lambda _item: self._refresh_media_summary())
        self.playlist_filter_input.textChanged.connect(self._apply_playlist_filter)
        self.nav_list.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.status_signal.connect(self.status_label.setText)
        self.probe_success_signal.connect(self._on_probe_success)
        self.probe_error_signal.connect(self._on_probe_error)
        self.probe_timeout_signal.connect(self._on_probe_timeout)
        self.download_error_signal.connect(self._on_download_error)
        self.download_finished_signal.connect(self._on_download_finished)

    def _set_playlist_mode_enabled(self, enabled: bool) -> None:
        self.select_items_radio.setEnabled(enabled)
        self.single_item_radio.setEnabled(True)
        if not enabled:
            self.single_item_radio.setChecked(True)

    def _set_playlist_selection_enabled(self, enabled: bool) -> None:
        self.items_list.setEnabled(enabled)
        self.select_all_button.setEnabled(enabled)
        self.clear_selection_button.setEnabled(enabled)

    def _is_select_mode(self) -> bool:
        return self._has_playlist_context and self.select_items_radio.isChecked()

    def _set_warning_text(self, text: str) -> None:
        self.warning_label.setText(text)
        self.warning_label.setVisible(bool(text.strip()))

    def _invalidate_validation(self) -> None:
        if self._suppress_invalidation or self._is_busy:
            return
        self._validated_media = None
        self._playlist_items = []
        self._has_playlist_context = False
        self.items_list.clear()
        self.playlist_filter_input.clear()
        self.playlist_total_label.setText("Total de itens: 0 | Selecionados: 0")
        self._set_warning_text("")
        self.media_info_text.setPlainText("Nenhuma midia validada ainda.")
        self.download_button.setEnabled(False)
        self._set_playlist_mode_enabled(False)
        self._set_playlist_selection_enabled(False)

    def _on_playlist_mode_change(self) -> None:
        if self._is_busy or not self._validated_media:
            return
        self._set_playlist_selection_enabled(self._is_select_mode())
        self._refresh_media_summary()

    def _choose_output(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Escolher pasta de destino",
            self.output_input.text().strip() or str(OUTPUT_DIR),
        )
        if not chosen:
            return
        self._suppress_invalidation = True
        try:
            self.output_input.setText(chosen)
        finally:
            self._suppress_invalidation = False
        self._persist_output_dir()

    def _persist_output_dir(self) -> bool:
        output_value = self.output_input.text().strip()
        if not output_value:
            return False
        try:
            persisted = save_output_dir(output_value)
            persisted_str = str(persisted)
            if self.output_input.text() != persisted_str:
                self._suppress_invalidation = True
                try:
                    self.output_input.setText(persisted_str)
                finally:
                    self._suppress_invalidation = False
            return True
        except Exception as exc:
            QMessageBox.critical(self, "Destino invalido", f"Nao foi possivel salvar a pasta de destino:\n{exc}")
            return False

    def _start_probe(self) -> None:
        url = self.url_input.text().strip()
        if not is_valid_url(url):
            QMessageBox.critical(self, "URL invalida", "Informe uma URL valida.")
            return
        if not self._persist_output_dir():
            QMessageBox.critical(self, "Destino invalido", "Informe uma pasta valida.")
            return
        if self._is_busy:
            return

        self._set_busy(True)
        self.status_signal.emit("Validando URL e carregando informacoes...")
        threading.Thread(target=self._probe_worker, args=(url,), daemon=True).start()

    def _probe_worker(self, url: str) -> None:
        downloader = YtDlpDownloader()
        result: dict[str, object] = {}
        error: dict[str, Exception] = {}
        has_list = "list" in parse_qs(urlparse(url).query)

        def _probe() -> None:
            try:
                result["media_info"] = downloader.get_media_info(url, download_playlist=False)
                result["playlist_items"] = downloader.get_playlist_items(url) if has_list else []
            except Exception as exc:
                error["exc"] = exc

        probe_thread = threading.Thread(target=_probe, daemon=True)
        probe_thread.start()
        probe_thread.join(timeout=45)

        if probe_thread.is_alive():
            self.probe_timeout_signal.emit()
            return

        try:
            media_info = result["media_info"]
            playlist_items = result.get("playlist_items", [])
            if not isinstance(media_info, MediaInfo):
                raise ValueError("Resposta invalida ao validar URL.")
            if not isinstance(playlist_items, list):
                playlist_items = []
            self.probe_success_signal.emit(media_info, playlist_items, has_list)
        except Exception as exc:
            self.probe_error_signal.emit(str(error.get("exc", exc)))

    def _on_probe_success(self, media_info: object, playlist_items_obj: object, has_list: bool) -> None:
        if not isinstance(media_info, MediaInfo):
            self._on_probe_error("Midia invalida retornada pela validacao.")
            return

        playlist_items = [item for item in (playlist_items_obj or []) if isinstance(item, PlaylistItem)]

        self._validated_media = media_info
        self._playlist_items = playlist_items
        self._has_playlist_context = has_list and bool(playlist_items)

        self._set_playlist_mode_enabled(self._has_playlist_context)
        self._populate_playlist_items()
        self._set_playlist_selection_enabled(self._is_select_mode())

        warnings: list[str] = []
        if has_list and not self._has_playlist_context:
            warnings.append("- URL de lista detectada, mas os itens nao puderam ser carregados.")
        if self._has_playlist_context:
            warnings.append("- Marque os itens desejados na pagina Playlist.")
        if self.audio_only_checkbox.isChecked() and not YtDlpDownloader.has_ffmpeg():
            warnings.append("- ffmpeg ausente: audio sera salvo no formato original, sem conversao para MP3.")
        if not YtDlpDownloader.has_js_runtime():
            warnings.append("- Runtime JS ausente (Node.js ou Deno): no YouTube alguns formatos podem faltar.")

        self._set_warning_text("\n".join(warnings))
        self._refresh_media_summary()
        self.status_signal.emit("Midia validada. Ajuste os itens e clique em Baixar.")
        self.download_button.setEnabled(True)
        self._set_busy(False)
        self.nav_list.setCurrentRow(1 if self._has_playlist_context else 2)

    def _on_probe_error(self, message: str) -> None:
        QMessageBox.critical(self, "URL sem midia valida", f"Nao foi possivel validar a URL ou obter a midia:\n{message}")
        self.status_signal.emit("Falha ao validar URL/midia.")
        self._set_busy(False)

    def _on_probe_timeout(self) -> None:
        QMessageBox.critical(self, "Tempo limite", "A validacao da URL demorou mais que 45 segundos.")
        self.status_signal.emit("Tempo limite ao validar URL/midia.")
        self._set_busy(False)

    def _populate_playlist_items(self) -> None:
        self.items_list.blockSignals(True)
        self.items_list.clear()
        for idx, item in enumerate(self._playlist_items, start=1):
            duration = self._format_duration(item.duration_seconds)
            list_item = QListWidgetItem(
                f"{idx:03d}  {item.title}\nDuracao: {duration}"
            )
            list_item.setFlags(list_item.flags() | Qt.ItemIsUserCheckable)
            list_item.setCheckState(Qt.Unchecked)
            list_item.setData(Qt.UserRole, idx - 1)
            list_item.setData(Qt.UserRole + 1, item.title.lower())
            hint = list_item.sizeHint()
            hint.setHeight(int(hint.height() * 1.6))
            list_item.setSizeHint(hint)
            self.items_list.addItem(list_item)
        self.items_list.blockSignals(False)
        self._update_playlist_totals()

    def _select_all_items(self) -> None:
        if not self._playlist_items:
            return
        self.items_list.blockSignals(True)
        for i in range(self.items_list.count()):
            item = self.items_list.item(i)
            if not item.isHidden():
                item.setCheckState(Qt.Checked)
        self.items_list.blockSignals(False)
        self._refresh_media_summary()

    def _clear_item_selection(self) -> None:
        self.items_list.blockSignals(True)
        for i in range(self.items_list.count()):
            self.items_list.item(i).setCheckState(Qt.Unchecked)
        self.items_list.blockSignals(False)
        self._refresh_media_summary()

    def _apply_playlist_filter(self, _text: str = "") -> None:
        text = self.playlist_filter_input.text().strip().lower()
        for i in range(self.items_list.count()):
            item = self.items_list.item(i)
            title = item.data(Qt.UserRole + 1) or ""
            item.setHidden(bool(text and text not in title))
        self._update_playlist_totals()

    def _update_playlist_totals(self) -> None:
        total = len(self._playlist_items)
        selected = len(self._checked_rows())
        self.playlist_total_label.setText(f"Total de itens: {total} | Selecionados: {selected}")

    def _checked_rows(self) -> list[int]:
        rows: list[int] = []
        for i in range(self.items_list.count()):
            if self.items_list.item(i).checkState() == Qt.Checked:
                original_index = self.items_list.item(i).data(Qt.UserRole)
                if isinstance(original_index, int):
                    rows.append(original_index)
        return rows

    def _refresh_media_summary(self) -> None:
        if not self._validated_media:
            return

        media_info = self._validated_media
        mode_text = "Audio" if self.audio_only_checkbox.isChecked() else "Video/audio original"
        if self._is_select_mode():
            checked = len(self._checked_rows())
            scope = f"Itens marcados da lista: {checked}/{len(self._playlist_items)}"
        else:
            scope = "Apenas item principal"

        text = (
            f"Titulo: {media_info.title}\n"
            f"Canal/Uploader: {media_info.uploader}\n"
            f"Duracao: {self._format_duration(media_info.duration_seconds)}\n"
            f"Modo de download: {mode_text}\n"
            f"Escopo: {scope}\n"
            f"Destino: {self.output_input.text().strip() or str(OUTPUT_DIR)}"
        )
        self.media_info_text.setPlainText(text)
        self._update_playlist_totals()

    def _start_download(self) -> None:
        if not self._persist_output_dir():
            QMessageBox.critical(self, "Destino invalido", "Informe uma pasta valida.")
            return
        if self._is_busy:
            return
        if not self._validated_media:
            QMessageBox.information(self, "Validacao necessaria", "Clique em Validar URL antes de baixar.")
            return

        urls_to_download: list[str]
        if self._is_select_mode():
            rows = self._checked_rows()
            if not rows:
                QMessageBox.information(self, "Selecao vazia", "Marque ao menos um item da lista.")
                return
            urls_to_download = [self._playlist_items[i].url for i in rows]
        else:
            urls_to_download = [self._validated_media.url]

        self._set_busy(True)
        self.status_signal.emit("Iniciando download...")
        output_dir = self.output_input.text().strip()
        extract_audio = self.audio_only_checkbox.isChecked()
        threading.Thread(target=self._download_worker, args=(urls_to_download, output_dir, extract_audio), daemon=True).start()

    def _download_worker(self, urls: list[str], output_dir: str, extract_audio: bool) -> None:
        downloader = YtDlpDownloader(progress_hook=lambda msg: self.status_signal.emit(msg))
        try:
            total = len(urls)
            for index, url in enumerate(urls, start=1):
                self.status_signal.emit(f"Baixando item {index}/{total}...")
                downloader.download(
                    DownloadOptions(
                        url=url,
                        output_dir=output_dir,
                        extract_audio=extract_audio,
                        download_playlist=False,
                    )
                )
            self.download_finished_signal.emit()
        except Exception as exc:
            self.download_error_signal.emit(str(exc))

    def _on_download_finished(self) -> None:
        QMessageBox.information(self, "Sucesso", "Download finalizado.")
        self.status_signal.emit("Concluido.")
        self._set_busy(False)
        self.nav_list.setCurrentRow(2)

    def _on_download_error(self, message: str) -> None:
        QMessageBox.critical(self, "Erro", f"Falha no download: {message}")
        self.status_signal.emit("Falha no download.")
        self._set_busy(False)

    def _set_busy(self, busy: bool) -> None:
        self._is_busy = busy
        self.validate_button.setEnabled(not busy)
        self.choose_output_button.setEnabled(not busy)
        self.url_input.setEnabled(not busy)
        self.output_input.setEnabled(not busy)
        self.audio_only_checkbox.setEnabled(not busy)
        self.single_item_radio.setEnabled(not busy)
        self.select_items_radio.setEnabled(not busy and self._has_playlist_context)
        self.nav_list.setEnabled(not busy)

        if busy:
            self.download_button.setEnabled(False)
            self.select_all_button.setEnabled(False)
            self.clear_selection_button.setEnabled(False)
            self.items_list.setEnabled(False)
        else:
            self.download_button.setEnabled(self._validated_media is not None)
            self._set_playlist_selection_enabled(self._is_select_mode())

    @staticmethod
    def _format_duration(duration_seconds: int | float | str | None) -> str:
        if duration_seconds is None:
            return "--:--"
        try:
            total_seconds = int(float(duration_seconds))
        except (TypeError, ValueError):
            return "--:--"
        if total_seconds <= 0:
            return "--:--"
        hours, rem = divmod(total_seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        if hours:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"
