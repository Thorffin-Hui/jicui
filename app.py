from flask import Flask, render_template, request, jsonify, flash, session, redirect, send_from_directory, make_response
from datetime import timedelta, datetime, timezone
import json
import os
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import ForeignKey, desc
import trace
import logging
from datetime import datetime
import pytz

logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)

app.secret_key = 'asdfjkl'  
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=1)
# 配置文件上传的目录
app.config['UPLOAD_FOLDER'] = 'uploads/certificates-file'
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'doc', 'docx', 'jpg', 'png'}
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
# 判断文件类型是否允许



#配置数据库，数据库使用postgresql，客户端工具使用pgadmin
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:asdf@localhost:5432/app'
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
#数据库类型= 'postgresql'
# port（一般不变） = 5432
# password（自行设置） = asdf
# 数据库用户名（自行设置） = 'postgres'
# adress = 'localhost'
# 数据库名称（手动创建） = 'app'


db = SQLAlchemy(app)

# 创建用户表
class User(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(128),nullable=False)
    email = db.Column(db.String(80),nullable=False)
    department = db.Column(db.String(80), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)


# 主界面
@app.route('/')
def index():
    username = session['username']
    return render_template('index.html',username=username)


""" 用户管理部分 """
#用户登录页面
@app.route('/login',methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        
        username = request.form.get('username')
        password = request.form.get('password')
        session.permanent = True

        user = User.query.filter_by(username=username, password=password).first()
        
        if user:
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            session['user_id'] = user.id
            
            #分层管理员和用户
            if user.is_admin:
                return redirect('user_submit_list')
            else:
                return redirect('user_form')
        else:
            flash('用户名和密码不符合，请重新登录或者联系管理员注册')
            return redirect('login')
        
                
    return render_template('login.html')

#用户注册页面
@app.route('/register', methods=['GET','POST'])
def register():

    # 检查admin登录状态
    if 'username' not in session:
            flash('请先登录')
            return redirect('login')
    
    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user.is_admin:
        flash('用户信息错误')
        return redirect('/')
    
    if request.method == 'POST':

            username = request.form.get('username')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            email = request.form.get('email')
            department = request.form.get('department')
            is_admin = request.form.get('is_admin', False)
            # logging.debug(password)
            # logging.debug(is_admin)
            # logging.debug(confirm_password)
            
            if password != confirm_password:
                flash('两次密码输入不一致，请重新输入')
                return render_template('register.html')

            if not username or not password:
                return jsonify({"error": "username and password required"}), 400
            
            if User.query.filter_by(username=username).first():
                return jsonify({"error": "username already exists"}), 400
            
            # is_admin变为布尔类型值
            is_admin = (is_admin == 'True')
            
            # 写入数据库
            user = User(username=username, password=password,email=email, department=department, is_admin=is_admin)

            try:
                db.session.add(user)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                return jsonify({"error": "数据库报错"}),500

            return render_template('register.html')        
    else:
        return render_template('register.html')

#查询用户列表
@app.route('/users', methods=['GET','POST'])
def users_manage():
    
    # 删除用户
    if request.method == 'POST':
        user_id = request.form.get('user_id')
        user = User.query.get(user_id)
    
        if user:
            db.session.delete(user)
            db.session.commit()

    users = User.query.all()
    return render_template('users.html', users=users)

#用户注销
@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return render_template('login.html')



""" 用户提交信息部分 """

# 1. 用户提交设备信息、溯源要求

#创建设备基本信息表
class Device(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey('user.id'), nullable=False)
    management_number = db.Column(db.String(80), nullable=False)
    device_name = db.Column(db.String(80),nullable=False)
    device_type = db.Column(db.String(80), nullable=False)
    manufacturing_number = db.Column(db.String(80), nullable=False)
    department = db.Column(db.String(80), nullable=False)
    remark = db.Column(db.String(80), nullable=False)

    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    state = db.Column(db.String(20), default='in-review')

    # 关系
    user = db.relationship('User', backref='devices')
    certificate_basic_info = db.relationship('CertificateBasicInfo', backref='devices', uselist=False)

# 创建溯源信息表
class Traceability(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey('user.id'), nullable=False)
    device_id = db.Column(db.Integer, ForeignKey('device.id'), nullable=False)
    program_name = db.Column(db.String(100),nullable=False)
    calibrated_point = db.Column(db.String(50),nullable=False)
    accuracy_level = db.Column(db.String(50),nullable=False)
    
    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

#配置路由
@app.route('/user_form', methods=['GET','POST'])
def user_form():

    # 检查登录状态
    if 'username' not in session:
            flash('请先登录')
            return redirect('login')
    
    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user:
        return redirect('login')

    # 获取设备基本信息和溯源信息
    if request.method == 'POST':
        
        # 获取设备基本信息
        management_number = request.form.get('management_number')
        device_name = request.form.get('device_name')
        device_type = request.form.get('device_type')
        manufacturing_number = request.form.get('manufacturing_number')
        department = request.form.get('department')
        remark = request.form.get('remark')
            
        device = Device(
            user_id=current_user.id,
            management_number=management_number,
            device_name=device_name,
            device_type=device_type,
            manufacturing_number=manufacturing_number,
            department=department,
            remark=remark
        )
        db.session.add(device)
        db.session.flush()  # 获取device.id


        # 获取并保存溯源信息
        count = int(request.form.get('record-count', 0))
        for i in range(1, count+1):
       
            program_name=request.form.get(f'program-name-{i}')
            calibrated_point=request.form.get(f'calibrated-point-{i}')
            accuracy_level=request.form.get(f'accuracy-level-{i}')

            if program_name and calibrated_point and accuracy_level:
                trace = Traceability(
                    user_id=current_user.id,
                    device_id=device.id,
                    program_name=program_name,
                    calibrated_point=calibrated_point,
                    accuracy_level=accuracy_level
                )          
                db.session.add(trace)
        
            db.session.commit()
        
        return redirect(request.url)
    # GET请求时渲染模板
    return render_template('user_form.html', username=session['username'])

#配置增加auto-fill-data的路由
@app.route('/add_auto_fill_data', methods=['GET', 'POST'])
def add_auto_fill_data():

    if request.method == 'POST':
        json_file_path = 'static/data/auto-fill.json'
        try:
            # 获取前端发送的JSON数据
            new_data = request.get_json()

            if not new_data or 'management_number' not in new_data:
                return jsonify({'success': False, 'message': 'Invalid data'}), 400

            # 读取现有JSON文件
            with open(json_file_path, 'r', encoding='utf-8') as f:
                existing_data = json.load(f)

            # 检查是否已存在同管理编号的记录
            if any(item['management_number'] == new_data['management_number'] for item in existing_data):
                return jsonify({'success': False, 'message': '管理编号已存在'}), 409

            # 将新数据添加到列表
            existing_data.append(new_data)

            # 写回JSON文件
            with open(json_file_path, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, ensure_ascii=False, indent=2)

            return jsonify({'success': True, 'message': '数据已成功写入'}), 200

        except Exception as e:
            print(f"Error: {e}")
            return jsonify({'success': False, 'message': '服务器错误'}), 500
    return render_template('add_auto_fill_data.html')

# 2. 管理员审核+填写

class CertificateBasicInfo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey('user.id'), nullable=False)
    device_id = db.Column(db.Integer, ForeignKey('device.id'), nullable=False)
    certificate_number = db.Column(db.String(50), nullable=False,)
    traceability_agency = db.Column(db.String(100), nullable=False)
    traceability_date = db.Column(db.Date, nullable=False)
    traceability_expiry = db.Column(db.Date, nullable=False)
    is_strong_check = db.Column(db.Boolean,nullable=False,default=False)
    certificate_nature = db.Column(db.String(20), nullable=False)
    has_authorization = db.Column(db.Boolean, nullable=False,default=False )
    technical_standard = db.Column(db.String(100), nullable=False)
    file_path = db.Column(db.String(200), nullable=True) 

    # 创建时间
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

# 配置路由 , boss: 文件上传
@app.route('/admin_form/<int:device_id>', methods=['GET','POST'])
def admin_form(device_id):

    # 验证用户登录
    if 'username' not in session:
        flash('请先登录', 'danger')
        return redirect('login')

    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user:
        flash('用户信息错误')
        return redirect('login')
    
    # 获取设备信息
    device = Device.query.get_or_404(device_id)

    # 获取溯源信息
    traceabilities = Traceability.query.filter_by(device_id=device_id).all()

    if request.method == 'POST':
        # --- 處理 FormData 請求 ---
        # FormData 請求的資料分為 request.form 和 request.files
        # 從 request.form['metadata'] 獲取 JSON 格式的文字資料
        try:
            metadata_str = request.form.get('metadata')
            print(metadata_str)
            if not metadata_str:
                return jsonify({"message": "缺少 metadata 参数"}), 400
            data = json.loads(metadata_str)
        except json.JSONDecodeError:
            return jsonify({"message": "metadata 参数格式不正确"}), 400

        # 判断是批准还是驳回操作
        if data.get('state') == 'rejected':
            device.state = 'rejected-1'  # 驳回时更新设备状态为 'rejected'
            db.session.commit()
            return redirect('/user_submit_list')  # 跳转到用户提交列表

        else:
            device.state = 'approved-1'  # 批准时更新设备状态为 'approved-1'

            # --- 處理檔案上傳 ---
            file = request.files.get('certificate')
            print(f'😡{file}')
            certificate_path = None
            if file and file.filename:
                # 使用 secure_filename 處理檔名，防止惡意攻擊
                filename = secure_filename(file.filename)
                # 建立檔案的完整儲存路徑
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                # 儲存檔案
                file.save(save_path)
                # 將檔案名稱（或完整路徑）儲存到資料庫
                certificate_path = filename


            # --- 保存证书信息到数据库 ---
            # 獲取額外的表單字段數據
            is_strong_check = data.get('strongCheck', False)
            has_authorization = data.get('authorization', False)


            # 保存证书信息
             # 建立 CertificateBasicInfo 實例
            cert_info = CertificateBasicInfo(
                user_id=current_user.id,
                device_id=device_id,
                certificate_number=data.get('certificateNumber'),  
                traceability_agency=data.get('traceabilityAgency'),
                traceability_date=datetime.strptime(data.get('traceabilityDate'), '%Y-%m-%d').date(),
                traceability_expiry=datetime.strptime(data.get('traceabilityExpiry'), '%Y-%m-%d').date(),
                is_strong_check=is_strong_check,
                certificate_nature=data.get('certificateNature'),
                has_authorization=has_authorization,
                technical_standard=data.get('technicalStandard'),
                file_path=certificate_path  # 新增的欄位
            )

            # 保存到数据库
            db.session.add(cert_info)
            db.session.commit()

            return redirect('/user_submit_list')


    # GET请求显示设备信息和溯源记录
    return render_template(
            'admin_form.html', 
            device=device, 
            traces=traceabilities)


# 3. 用户填写溯源结果

class TraceabilityResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey('user.id'), nullable=False)
    device_id = db.Column(db.Integer, ForeignKey('device.id'), nullable=False)
    # User.traces 可查该用户所有溯源记录
    calibrated_point = db.Column(db.String(100),nullable=False)
    accuracy_level = db.Column(db.String(50),nullable=False)
    conclusion = db.Column(db.String(50),nullable=False)
    remark = db.Column(db.String(50),nullable=False)
    
    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/user_form_followed/<int:device_id>', methods=['GET', 'POST'])
def user_form_followed(device_id):
    # 验证用户登录
    if 'username' not in session:
        flash('请先登录', 'danger')
        return redirect('login')

    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user:
        flash('用户信息错误')
        return redirect('login')
    
    # 获取设备信息
    device = Device.query.get_or_404(device_id)

    # 获取溯源信息
    traceabilities = Traceability.query.filter_by(device_id=device_id).all()

    #获取证书信息
    cert = CertificateBasicInfo.query.filter_by(device_id=device_id).first()

    if request.method == 'POST':

        device.state = 'in-review-2'
        
        for i in range(1, len(traceabilities)+1):
       
            calibrated_point=request.form.get(f'calibrated-point-{i}')
            accuracy_level=request.form.get(f'accuracy-level-{i}')
            conclusion=request.form.get(f'conclusion-{i}')
            remark=request.form.get(f'remark-{i}')
            print(f'calibrated point: {calibrated_point}')
            print(f'accuracy level: {accuracy_level}')
            print(f'conclusion: {conclusion}')
            print(f'conclusion type: {type(conclusion)}')
            print(f'remark: {remark}')

            if conclusion and calibrated_point and accuracy_level and remark:
                trace_result = TraceabilityResult(
                    user_id=current_user.id,
                    device_id=device.id,
                    calibrated_point=calibrated_point,
                    accuracy_level=accuracy_level,
                    conclusion=conclusion,
                    remark=remark
                )          
            db.session.add(trace_result)
            
        db.session.commit()
        return redirect('/user_submit_list')

        # GET请求显示设备信息和溯源记录
    return render_template(
            'user_form_followed.html', 
            device=device, 
            traces=traceabilities,
            cert=cert
            )
 
# 文件下载
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    # response = make_response(send_from_directory(app.config['UPLOAD_FOLDER'], filename))
    # # 強制瀏覽器下載檔案
    # response.headers['Content-Disposition'] = f'attachment; filename={filename}'
    # return response
# 4. 其它信息及结论

class OtherInfoConclusion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey('user.id'), nullable=False)
    device_id = db.Column(db.Integer, ForeignKey('device.id'), nullable=False)
    is_authorize_check = db.Column(db.Boolean,nullable=False,default=False)
    measurement_confirm_basis= db.Column(db.String(100), nullable=False)
    is_calibration_factor = db.Column(db.Boolean,nullable=False,default=False)
    confirm_conclusion = db.Column(db.String(20), nullable=False)
    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

#配置路由
@app.route('/admin_form_followed/<int:device_id>', methods=['GET', 'POST'])
def admin_form_followed(device_id):

    # 验证用户登录
    if 'username' not in session:
        flash('请先登录', 'danger')
        return redirect('login')

    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user:
        flash('用户信息错误')
        return redirect('login')

     # 获取设备信息
    device = Device.query.get_or_404(device_id)

    # 获取溯源信息
    traceabilities = Traceability.query.filter_by(device_id=device_id).all()

    # 获取证书信息
    cert = CertificateBasicInfo.query.filter_by(device_id=device_id).first()

    # 获取溯源结果信息
    traceabilityresult = TraceabilityResult.query.filter_by(device_id=device_id).all()

    if request.method == 'POST':
        # 获取 JSON 数据
        data = request.get_json()
        print(data)

        if data['state'] == 'rejected':
            device.state = 'rejected-2'
            db.session.commit()
            return redirect('/user_submit_list')
        else:
            device.state = 'done'

            # 处理布尔字段
            is_authorize_check = data['is_authorize_check']
            is_calibration_factor = data['is_calibration_factor']
            
            # 创建并保存 OtherInfoConclusion
            other_info_conclusion = OtherInfoConclusion(
                user_id=current_user.id,
                device_id=device_id,
                is_authorize_check=is_authorize_check,
                measurement_confirm_basis=data['measurement_confirm_basis'],
                is_calibration_factor=is_calibration_factor,
                confirm_conclusion=data['confirm_conclusion'],
            )

            db.session.add(other_info_conclusion)
            db.session.commit()

            # 返回 JSON 响应
            return redirect('/user_submit_list')

    return render_template(
        'admin_form_followed.html', 
        device=device, 
        traces=traceabilities,
        cert=cert,
        results=traceabilityresult
    )

# 5. 展示整张表
@app.route('/show_form/<int:device_id>', methods=['GET'])
def show_form(device_id):

     # 验证用户登录
    if 'username' not in session:
        flash('请先登录', 'danger')
        return redirect('login')

    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user:
        flash('用户信息错误')
        return redirect('login')

    # 获取设备信息
    device = Device.query.get_or_404(device_id)
    print(f'device:{device}')

    # 获取溯源信息
    traceabilities = Traceability.query.filter_by(device_id=device_id).all()
    print(f"找到 {len(traceabilities)} 条溯源记录:")

    #获取证书信息
    cert = CertificateBasicInfo.query.filter_by(device_id=device_id).first()
 
    #获取溯源结果信息
    traceabilityresult = TraceabilityResult.query.filter_by(device_id=device_id).all()
    print(f"找到 {len(traceabilityresult)} 条溯源结果记录:")

    other_info = OtherInfoConclusion.query.filter_by(device_id=device_id).first()

    # GET请求显示设备信息和溯源记录
    return render_template(
            'show_form.html', 
            username=session['username'],
            device=device, 
            traces=traceabilities,
            cert=cert,
            results=traceabilityresult,
            other = other_info
            )


# 6. 展示信息表的列表
def convert_to_shanghai_time(utc_time):
    """将 UTC 时间转换为上海时间"""
    shanghai_tz = pytz.timezone('Asia/Shanghai')
    return utc_time.replace(tzinfo=pytz.utc).astimezone(shanghai_tz)

@app.route('/user_submit_list', methods=['GET', 'POST'])
def user_submit_list():
    
    # 检查登录状态
    if 'username' not in session:
            flash('请先登录')
            return redirect('login')
    
    current_user = User.query.filter_by(username=session['username']).first()
    if not current_user:
        flash('用户信息错误')
        return redirect('login')
    
    # 当前会话人物
    username = session['username']
    user = User.query.filter_by(username=username).first()

    if request.method == 'POST':
        management_number = request.form.get('management_number')
        devices = Device.query.filter_by(management_number=management_number).order_by(desc(Device.created_at)).all()
        #身份
        if user.is_admin:
            for device in devices:
                if device.created_at:
                    device.created_at = convert_to_shanghai_time(device.created_at)
                if device.state == 'in-review':
                    device.state = 'need-review'
                elif device.state  == 'approved-1':
                    device.state = 'need-post'
                elif device.state  == 'in-review-2':
                    device.state = 'need-review-2'
        else:
            for device in devices:
                if device.created_at:
                    device.created_at = convert_to_shanghai_time(device.created_at)

        return render_template('user_submit_list.html', username=username, devices=devices)

    # query all
    # Check if the user is an admin
    else:
        devices = Device.query.order_by(desc(Device.created_at)).all()
        if user.is_admin:
            for device in devices:
                if device.created_at:
                    device.created_at = convert_to_shanghai_time(device.created_at)
                if device.state == 'in-review':
                    device.state = 'need-review'
                elif device.state  == 'approved-1':
                    device.state = 'need-post'
                elif device.state  == 'in-review-2':
                    device.state = 'need-review-2'
            
        else:
            for device in devices:
                if device.created_at:
                    device.created_at = convert_to_shanghai_time(device.created_at)

        return render_template('user_submit_list.html', username=username, devices=devices)

@app.route('/week_list', methods=['GET'])
def week_list():
    return render_template('week_list.html')

@app.route('/month_list', methods=['GET'])
def month_list():
    return render_template('month_list.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    
    app.run(debug=True)
