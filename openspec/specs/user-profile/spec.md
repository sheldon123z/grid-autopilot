# User Profile Specification

用户资料查看与编辑功能，包括个人信息管理和密码修改。

## ADDED Requirements

### Requirement: User can view their profile
系统 SHALL 提供用户资料页面，显示当前登录用户的个人信息。

#### Scenario: View profile page
- **WHEN** 已登录用户访问 `/admin/profile` 页面
- **THEN** 系统显示用户的以下信息：用户名、邮箱、头像、联系方式、注册时间、最后登录时间

#### Scenario: Unauthenticated access
- **WHEN** 未登录用户访问 `/admin/profile` 页面
- **THEN** 系统重定向到登录页面

---

### Requirement: User can edit their basic information
系统 SHALL 允许用户编辑自己的基本信息，包括显示名称、联系方式、头像。

#### Scenario: Successful profile update
- **WHEN** 用户修改显示名称为 "张三" 并点击保存
- **THEN** 系统更新用户信息并显示成功提示

#### Scenario: Invalid input validation
- **WHEN** 用户输入超过 100 字符的显示名称
- **THEN** 系统显示验证错误提示 "显示名称不能超过 100 字符"

#### Scenario: Email format validation
- **WHEN** 用户修改邮箱为无效格式 "invalid-email"
- **THEN** 系统显示验证错误提示 "请输入有效的邮箱地址"

---

### Requirement: User can change their password
系统 SHALL 提供安全的密码修改功能，要求验证当前密码。

#### Scenario: Successful password change
- **WHEN** 用户输入正确的当前密码和符合要求的新密码
- **THEN** 系统更新密码并显示成功提示，并要求用户重新登录

#### Scenario: Incorrect current password
- **WHEN** 用户输入错误的当前密码
- **THEN** 系统显示错误提示 "当前密码不正确"

#### Scenario: Weak new password
- **WHEN** 用户输入的新密码不符合强度要求（少于 8 字符或无特殊字符）
- **THEN** 系统显示错误提示 "密码必须至少 8 字符，包含字母、数字和特殊字符"

#### Scenario: Password mismatch confirmation
- **WHEN** 用户输入的新密码和确认密码不一致
- **THEN** 系统显示错误提示 "两次输入的密码不一致"

---

### Requirement: User can upload avatar
系统 SHALL 允许用户上传个人头像，支持常见图片格式。

#### Scenario: Successful avatar upload
- **WHEN** 用户上传一张 200KB 的 JPEG 图片
- **THEN** 系统保存头像并在页面上显示新头像

#### Scenario: File too large
- **WHEN** 用户上传一张超过 2MB 的图片
- **THEN** 系统显示错误提示 "图片大小不能超过 2MB"

#### Scenario: Invalid file type
- **WHEN** 用户上传一个 PDF 文件
- **THEN** 系统显示错误提示 "仅支持 JPG, PNG, GIF 格式的图片"

---

### Requirement: User can view their roles and permissions
系统 SHALL 在用户资料页显示用户当前拥有的角色和权限（只读）。

#### Scenario: View roles list
- **WHEN** 用户访问资料页的权限部分
- **THEN** 系统显示用户拥有的所有角色名称

#### Scenario: View permissions list
- **WHEN** 用户点击展开权限详情
- **THEN** 系统显示用户所有角色对应的权限列表
