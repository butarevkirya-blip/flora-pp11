import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QDialog
)
from PyQt5.QtCore import Qt

from db import get_connection
from catalog_tab import CatalogTab
from cart_tab import CartTab
from orders_tab import OrdersTab


class LoginDialog(QDialog):
    """Диалоговое окно для входа в систему по логину."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Вход в систему «Флора»")
        self.setFixedSize(300, 150)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Введите ваш логин:"))

        self.login_input = QLineEdit()
        layout.addWidget(self.login_input)

        btn_login = QPushButton("Войти")
        btn_login.clicked.connect(self.try_login)
        layout.addWidget(btn_login)

        self.setLayout(layout)
        self.user_id = None
        self.full_name = None
        self.role = None

    def try_login(self):
        login = self.login_input.text().strip()
        if not login:
            QMessageBox.warning(self, "Ошибка", "Логин не может быть пустым")
            return

        conn = get_connection()
        if not conn:
            QMessageBox.critical(self, "Ошибка БД", "Не удалось подключиться к базе данных")
            return

        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT u.user_id, u.full_name, r.role_name
                FROM users u
                JOIN roles r ON r.role_id = u.role_id
                WHERE u.login = %s
            """, (login,))
            row = cur.fetchone()
            if not row:
                QMessageBox.warning(self, "Ошибка", "Пользователь с таким логином не найден")
                return

            self.user_id, self.full_name, self.role = row
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()


class MainWindow(QMainWindow):
    def __init__(self, user_id, full_name, role):
        super().__init__()
        self.user_id = user_id
        self.full_name = full_name
        self.role = role

        self.setWindowTitle("Флора: Менеджер заказов")
        self.resize(1200, 800)

        top_panel = QWidget()
        top_layout = QHBoxLayout()
        top_layout.addStretch()
        user_label = QLabel(f"Пользователь: {full_name}")
        user_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        top_layout.addWidget(user_label)
        top_panel.setLayout(top_layout)

        self.cart_tab = CartTab(user_id, on_order_created=self.refresh_catalog)
        self.catalog_tab = CatalogTab(cart_tab=self.cart_tab)
        self.orders_tab = OrdersTab(role=role)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.catalog_tab, "Каталог")
        self.tabs.addTab(self.cart_tab, "Корзина")
        self.tabs.addTab(self.orders_tab, "Заказы")

        if role == "user":
            self.tabs.setTabEnabled(2, False)

        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.addWidget(top_panel)
        main_layout.addWidget(self.tabs)
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

    def refresh_catalog(self):
        self.catalog_tab.load_products()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    login_dialog = LoginDialog()
    if login_dialog.exec_() == QDialog.Accepted:
        window = MainWindow(
            login_dialog.user_id,
            login_dialog.full_name,
            login_dialog.role
        )
        window.show()
        sys.exit(app.exec_())