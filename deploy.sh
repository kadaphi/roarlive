#!/bin/bash

echo "Deploying RoarLive Backend..."

# Install dependencies
pip3 install -r requirements.txt --break-system-packages

# Copy nginx config
cp nginx.conf /etc/nginx/sites-available/roarlive
ln -sf /etc/nginx/sites-available/roarlive /etc/nginx/sites-enabled/roarlive
rm -f /etc/nginx/sites-enabled/default

# Test and restart nginx
nginx -t && systemctl restart nginx

# Copy and enable systemd service
cp roarlive.service /etc/systemd/system/roarlive.service
systemctl daemon-reload
systemctl enable roarlive
systemctl restart roarlive

echo "Deployment complete!"
echo "API running at http://159.89.2.237"
echo "Check status: systemctl status roarlive"
echo "View logs: journalctl -u roarlive -f"
