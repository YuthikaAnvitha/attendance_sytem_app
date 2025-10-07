import redis

# Connect to Redis Client
hostname = 'redis-12236.c330.asia-south1-1.gce.redns.redis-cloud.com'
port = 12236
password = 'VmbHPxUWskFhjrD4joY9LOWdQuecA4nO'

r = redis.StrictRedis(host=hostname,
                      port=port,
                      password=password)


# Simulated Logs
with open('simulated_logs.txt', 'r') as f:
    logs_text = f.read()

encoded_logs = logs_text.split('\n')

# Push into Redis database
r.lpush('attendance:logs', *encoded_logs)
