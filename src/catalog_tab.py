import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QLabel, QFrame,
    QComboBox, QLineEdit, QMessageBox, QDialog
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt

from db import get_connection
from product_dialog import ProductDialog

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ProductCard(QFrame):
    """Одна карточка товара в каталоге."""

    def __init__(self, data, on_click_callback):
        super().__init__()
        self.data = data
        self.on_click_callback = on_click_callback
        self.setFrameShape(QFrame.StyledPanel)
        self.setCursor(Qt.PointingHandCursor)

        base_style = (
            "QFrame { border: 1px solid #cccccc; border-radius: 6px; "
            "padding: 6px; }"
        )
        self.setStyleSheet(base_style)

        layout = QHBoxLayout()

        # --- Картинка ---
        image_label = QLabel()
        image_path = data["image_path"]

        pixmap = QPixmap()
        if image_path:
            full_path = os.path.join(BASE_DIR, image_path)
            pixmap = QPixmap(full_path)

        if pixmap.isNull():
            placeholder = os.path.join(BASE_DIR, "resources", "picture.png")
            pixmap = QPixmap(placeholder)

        if not pixmap.isNull():
            image_label.setPixmap(pixmap.scaled(120, 120, Qt.KeepAspectRatio))

        image_label.setFixedSize(130, 130)
        image_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(image_label)

        # --- Текст ---
        text_layout = QVBoxLayout()
        text_layout.addWidget(QLabel(f"<b>{data['name']}</b>"))
        text_layout.addWidget(QLabel(f"Категория: {data['category']}"))
        text_layout.addWidget(QLabel(f"Поставщик: {data['supplier'] or '—'}"))
        text_layout.addWidget(QLabel(f"Состав: {data['composition'] or '—'}"))
        text_layout.addWidget(
            QLabel(f"Цена со скидкой: {data['price_with_discount']:.2f} ₽")
        )
        text_layout.addWidget(QLabel(f"Остаток: {data['total_stock']} шт."))
        layout.addLayout(text_layout)

        self.setLayout(layout)

        # --- Подсветка, если остаток <= 3 ---
        if data["total_stock"] <= 3:
            self.setStyleSheet(
                "QFrame { border: 1px solid #cccccc; border-radius: 6px; "
                "padding: 6px; background-color: #ffcccc; }"
            )

    def mousePressEvent(self, event):
        """Клик по карточке — открывает диалог выбора варианта."""
        if event.button() == Qt.LeftButton:
            self.on_click_callback(self.data)


class CatalogTab(QWidget):
    """Вкладка «Каталог»: фильтры + список карточек."""

    def __init__(self, cart_tab=None):
        super().__init__()
        self.cart_tab = cart_tab

        main_layout = QVBoxLayout()

        # --- Панель фильтров ---
        filter_layout = QHBoxLayout()

        filter_layout.addWidget(QLabel("Сортировка:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["По цене ↑", "По цене ↓"])
        self.sort_combo.currentIndexChanged.connect(self.load_products)
        filter_layout.addWidget(self.sort_combo)

        filter_layout.addWidget(QLabel("Категория:"))
        self.category_combo = QComboBox()
        self.category_combo.addItem("Все категории")
        self.category_combo.currentIndexChanged.connect(self.load_products)
        filter_layout.addWidget(self.category_combo)

        filter_layout.addWidget(QLabel("Поиск:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Название или состав...")
        self.search_edit.textChanged.connect(self.load_products)
        filter_layout.addWidget(self.search_edit)

        main_layout.addLayout(filter_layout)

        # --- Область прокрутки с карточками ---
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll.setWidget(self.scroll_content)

        main_layout.addWidget(self.scroll)

        self.setLayout(main_layout)

        self.load_categories()
        self.load_products()

    def load_categories(self):
        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT DISTINCT category FROM products ORDER BY category")
            for row in cur.fetchall():
                self.category_combo.addItem(row[0])
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def load_products(self):
        # Удаляем старые карточки
        while self.scroll_layout.count():
            item = self.scroll_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        conn = get_connection()
        if not conn:
            return

        try:
            cur = conn.cursor()

            query = """
                SELECT product_id, name, category, supplier, composition,
                       price_with_discount, total_stock, image_path
                FROM v_product_catalog
                WHERE 1=1
            """
            params = []

            if self.category_combo.currentText() != "Все категории":
                query += " AND category = %s"
                params.append(self.category_combo.currentText())

            search_text = self.search_edit.text().strip()
            if search_text:
                query += " AND (name ILIKE %s OR composition ILIKE %s)"
                params.extend([f"%{search_text}%", f"%{search_text}%"])

            if self.sort_combo.currentText() == "По цене ↑":
                query += " ORDER BY price_with_discount ASC"
            else:
                query += " ORDER BY price_with_discount DESC"

            cur.execute(query, params)
            columns = [desc[0] for desc in cur.description]

            for row in cur.fetchall():
                data = dict(zip(columns, row))
                card = ProductCard(data, self.on_card_clicked)
                self.scroll_layout.addWidget(card)

            self.scroll_layout.addStretch()

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def on_card_clicked(self, data):
        """Открывает диалог выбора варианта и добавляет в корзину."""
        dialog = ProductDialog(data["product_id"], self)
        if dialog.exec_() == QDialog.Accepted:
            if self.cart_tab:
                self.cart_tab.add_item(
                    dialog.selected_variant_id,
                    data["name"],
                    dialog.selected_size,
                    dialog.selected_quantity,
                    dialog.selected_price
                )
                QMessageBox.information(
                    self, "Добавлено",
                    f"«{data['name']}» ({dialog.selected_size}) x {dialog.selected_quantity} "
                    f"добавлен в корзину"
                )