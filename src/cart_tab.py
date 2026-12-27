from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QMessageBox
)
from PyQt5.QtCore import Qt

from db import get_connection


class CartTab(QWidget):
    """Вкладка «Корзина»."""

    def __init__(self, user_id, on_order_created=None):
        super().__init__()
        self.user_id = user_id
        self.on_order_created = on_order_created
        self.items = []  # список словарей: variant_id, name, size, quantity, unit_price

        layout = QVBoxLayout()

        layout.addWidget(QLabel("<b>Корзина</b>"))

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["Товар", "Размер", "Количество", "Цена за ед.", "Сумма"]
        )
        layout.addWidget(self.table)

        # Итог
        self.total_label = QLabel("Итого: 0.00 ₽")
        self.total_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(self.total_label)

        # Кнопки
        btn_layout = QHBoxLayout()
        btn_clear = QPushButton("Очистить корзину")
        btn_clear.clicked.connect(self.clear_cart)
        btn_checkout = QPushButton("Оформить заказ")
        btn_checkout.clicked.connect(self.checkout)
        btn_layout.addWidget(btn_clear)
        btn_layout.addWidget(btn_checkout)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.refresh_table()

    def add_item(self, variant_id, name, size, quantity, unit_price):
        """Добавляет позицию в корзину (или увеличивает количество)."""
        for item in self.items:
            if item["variant_id"] == variant_id:
                item["quantity"] += quantity
                self.refresh_table()
                return
        self.items.append({
            "variant_id": variant_id,
            "name": name,
            "size": size,
            "quantity": quantity,
            "unit_price": unit_price
        })
        self.refresh_table()

    def clear_cart(self):
        self.items = []
        self.refresh_table()

    def refresh_table(self):
        self.table.setRowCount(len(self.items))
        total = 0.0

        for i, item in enumerate(self.items):
            line_total = item["quantity"] * item["unit_price"]
            total += line_total

            self.table.setItem(i, 0, QTableWidgetItem(item["name"]))
            self.table.setItem(i, 1, QTableWidgetItem(item["size"]))
            self.table.setItem(i, 2, QTableWidgetItem(str(item["quantity"])))
            self.table.setItem(i, 3, QTableWidgetItem(f"{item['unit_price']:.2f} ₽"))
            self.table.setItem(i, 4, QTableWidgetItem(f"{line_total:.2f} ₽"))

        self.total_label.setText(f"Итого: {total:.2f} ₽")

    def checkout(self):
        """Оформляет заказ в транзакции с блокировкой строк остатков."""
        if not self.items:
            QMessageBox.warning(self, "Корзина пуста", "Добавьте товары перед оформлением")
            return

        conn = get_connection()
        if not conn:
            QMessageBox.critical(self, "Ошибка БД", "Не удалось подключиться к базе данных")
            return

        try:
            conn.autocommit = False
            cur = conn.cursor()

            # 1. Создаём заказ
            cur.execute(
                "INSERT INTO orders (user_id) VALUES (%s) RETURNING order_id",
                (self.user_id,)
            )
            order_id = cur.fetchone()[0]

            # 2. Для каждой позиции блокируем строку остатка и проверяем количество
            for item in self.items:
                cur.execute(
                    "SELECT quantity FROM stock_items WHERE variant_id = %s FOR UPDATE",
                    (item["variant_id"],)
                )
                row = cur.fetchone()
                if row is None:
                    raise ValueError(f"Вариант {item['variant_id']} не найден")
                available = row[0]
                if item["quantity"] > available:
                    raise ValueError(
                        f"Недостаточно товара «{item['name']}» ({item['size']}): "
                        f"доступно {available}, запрошено {item['quantity']}"
                    )

                # Уменьшаем остаток
                cur.execute(
                    "UPDATE stock_items SET quantity = quantity - %s WHERE variant_id = %s",
                    (item["quantity"], item["variant_id"])
                )

                # Добавляем позицию заказа с зафиксированной ценой
                cur.execute(
                    """INSERT INTO order_items (order_id, variant_id, quantity, unit_price)
                       VALUES (%s, %s, %s, %s)""",
                    (order_id, item["variant_id"], item["quantity"], item["unit_price"])
                )

            conn.commit()
            QMessageBox.information(
                self, "Успех",
                f"Заказ №{order_id} успешно оформлен!"
            )
            self.clear_cart()

            if self.on_order_created:
                self.on_order_created()

        except (Exception,) as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка оформления", str(e))
        finally:
            if conn:
                conn.close()