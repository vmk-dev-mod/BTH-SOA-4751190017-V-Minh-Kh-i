const express = require('express');
const jwt = require('jsonwebtoken');

const app = express();
app.use(express.json());

const SECRET_KEY = "your_secret_key_here"; // Khóa bí mật ký JWT

// Bảng User giả lập dựa theo phụ lục đề bài[cite: 1]
const users = [
    {
        IdUser: 1,
        UserName: "admin",
        Password: "123", // Mật khẩu mẫu client gửi lên[cite: 1]
        Token: null
    }
];

// 1. API Đăng nhập
app.post('/login', (req, res) => {
    const { userName, password } = req.body;

    const user = users.find(u => u.UserName === userName && u.Password === password);

    if (!user) {
        return res.status(401).json({ message: "Tài khoản hoặc mật khẩu không chính xác!" });
    }

    const token = jwt.sign(
        { id: user.IdUser, userName: user.UserName },
        SECRET_KEY,
        { expiresIn: '1h' }
    );

    user.Token = token;

    return res.json({
        message: "Đăng nhập thành công!",
        token: token
    });
});

// 2. Middleware xác thực Token
function authenticateToken(req, res, next) {
    const authHeader = req.headers['authorization'];
    const token = authHeader && authHeader.split(' ')[1];

    if (!token) {
        return res.status(401).json({ message: "Không tìm thấy Token truy cập!" });
    }

    jwt.verify(token, SECRET_KEY, (err, decodedUser) => {
        if (err) {
            return res.status(403).json({ message: "Token không hợp lệ hoặc đã hết hạn!" });
        }
        req.user = decodedUser;
        next();
    });
}

// 3. API xác thực token /auth
app.get('/auth', authenticateToken, (req, res) => {
    res.json({
        message: "Xác thực token thành công!",
        userData: req.user
    });
});

// 4. API "Hello World" được bảo vệ bởi Middleware
app.get('/hello', authenticateToken, (req, res) => {
    res.send(`Hello World! Chào mừng ${req.user.userName} đã xác thực thành công.`);
});

// Lắng nghe cổng 3000
app.listen(3000, () => {
    console.log("Server đang chạy tại http://localhost:3000");
});