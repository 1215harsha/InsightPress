# AWS Free Tier Deployment Guide for InsightPress

Running a Machine Learning application (with heavy dependencies like Prophet and Scikit-Learn) on an AWS EC2 `t2.micro` (1GB RAM) can result in crashes due to Out-Of-Memory (OOM) errors. 

This guide provides the exact steps to successfully deploy InsightPress on the **AWS Free Tier** without crashes by utilizing Swap Space.

## 1. Provision Your EC2 Instance
1. Go to the AWS Console and navigate to **EC2**.
2. Click **Launch Instance**.
3. Choose **Ubuntu Server 22.04 LTS** (Free Tier eligible).
4. Instance Type: **t2.micro** (1 vCPU, 1 GB Memory).
5. Create a new Key Pair (save the `.pem` file safely) or use an existing one.
6. Under Network Settings, ensure you **Allow HTTP** (Port 80) and **Allow SSH** (Port 22) traffic from anywhere (0.0.0.0/0).
7. Configure Storage: Increase to **30 GB** (Free tier allows up to 30GB of EBS storage).
8. Launch the instance.

## 2. SSH into your Instance
```bash
ssh -i /path/to/your-key.pem ubuntu@<your-ec2-public-ip>
```

## 3. Create a Swap File (CRITICAL STEP)
Since the `t2.micro` only has 1GB of RAM, we must add virtual memory (Swap) so the OS doesn't kill the Python process when installing or running ML libraries.

Run these commands on your EC2 terminal:
```bash
# Create a 2GB swap file
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# Make the swap file permanent across reboots
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 4. Install Dependencies
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-venv git tmux -y

# WeasyPrint requires some system libraries for PDF generation
sudo apt-get install -y libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libharfbuzz-icu0
```

## 5. Clone the Repository & Setup Python Environment
```bash
git clone https://github.com/1215harsha/InsightPress.git
cd InsightPress

python3 -m venv venv
source venv/bin/activate

# Install requirements (This might take a few minutes, don't interrupt it)
pip install -r requirements.txt
```

## 6. Configure Environment Variables
Create a `.env` file in the `InsightPress` directory:
```bash
nano .env
```
Paste your API keys:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_DEFAULT_REGION=us-east-1
```
*(Press `CTRL+X`, then `Y`, then `ENTER` to save).*

## 7. Run the Application in the Background
To ensure the app keeps running even after you close the SSH session, use `tmux`:

```bash
# Start a new tmux session
tmux new -s insightpress

# Ensure you are in the virtual environment
source venv/bin/activate

# Run Streamlit on port 80 using sudo so it's accessible directly via IP
sudo env PATH=$PATH GOOGLE_API_KEY=$GOOGLE_API_KEY AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY AWS_DEFAULT_REGION=$AWS_DEFAULT_REGION venv/bin/streamlit run app.py --server.port 80
```

> **Note:** To exit the `tmux` session without stopping the app, press `CTRL+B`, then release and press `D` (Detach).

## 8. Access Your App
Open your browser and navigate to your EC2 instance's Public IPv4 address:
`http://<your-ec2-public-ip>`

Congratulations! InsightPress is now running live on AWS for free.
