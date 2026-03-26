# FreeRADIUS Image with REST module fixed

FROM freeradius/freeradius-server:latest

# Remove default sites
RUN rm -f /etc/freeradius/sites-enabled/default \
          /etc/freeradius/sites-enabled/inner-tunnel

# Disable modules that depend on inner-tunnel or eap to avoid startup errors
RUN rm -f /etc/freeradius/mods-enabled/eap \
          /etc/freeradius/mods-enabled/mschap \
          /etc/freeradius/mods-enabled/chap \
          /etc/freeradius/mods-enabled/digest \
          /etc/freeradius/mods-enabled/ntlm_auth

# Copy custom configs
COPY clients.conf /etc/freeradius/clients.conf
COPY mods-enabled/rest /etc/freeradius/mods-enabled/rest
COPY sites-enabled/default /etc/freeradius/sites-enabled/default
COPY users /etc/freeradius/mods-config/files/authorize

# Fix permissions! FreeRADIUS will fail to start if files are globally writable
RUN chown -R freerad:freerad /etc/freeradius/ && \
    chmod 640 /etc/freeradius/clients.conf && \
    chmod 640 /etc/freeradius/mods-enabled/rest && \
    chmod 640 /etc/freeradius/sites-enabled/default && \
    chmod 640 /etc/freeradius/mods-config/files/authorize

# Run FreeRADIUS in debug mode to see why Auth-Type Accept fails
CMD ["freeradius", "-X"]
