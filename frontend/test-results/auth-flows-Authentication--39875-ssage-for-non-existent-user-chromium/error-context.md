# Page snapshot

```yaml
- generic [ref=e2]:
  - generic [ref=e4]:
    - generic [ref=e5]:
      - img [ref=e7]
      - heading "电网自主巡航系统" [level=1] [ref=e10]
      - paragraph [ref=e11]: 登录您的账户
    - generic [ref=e12]:
      - generic [ref=e13]:
        - generic [ref=e14]:
          - generic [ref=e15]: 用户名*
          - textbox "用户名*" [disabled] [ref=e17]:
            - /placeholder: 请输入用户名
            - text: nonexistent_user_12345
        - generic [ref=e18]:
          - generic [ref=e19]: 密码*
          - generic [ref=e20]:
            - textbox "密码*" [disabled] [ref=e21]:
              - /placeholder: 请输入密码
              - text: SomePassword@123
            - button [ref=e22] [cursor=pointer]:
              - img [ref=e23]
        - generic [ref=e27] [cursor=pointer]:
          - checkbox "记住我" [disabled] [ref=e28]
          - generic [ref=e29]: 记住我
        - button "登录中..." [disabled] [ref=e30]: 登录中...
      - generic [ref=e32]:
        - link "忘记密码？" [ref=e33] [cursor=pointer]:
          - /url: /forgot-password
        - paragraph [ref=e34]:
          - text: 还没有账户？
          - link "立即注册" [ref=e35] [cursor=pointer]:
            - /url: /register
    - paragraph [ref=e36]: © 2026 电网自主巡航系统 版权所有
  - button "打开AI对话" [ref=e37] [cursor=pointer]:
    - img [ref=e38]
```