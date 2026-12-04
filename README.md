# Infrastructure

This repo is how I deploy most of my self-hosted services. I
run as many things as possible rootless podman quadlets. I
have a single Dell Poweredge r730 running a custom Fedora
IoT image, which you can find at
[aidan-dubs/os-images](https://github.com/aidan-dubs/os-images).

## Todo

**Main Sevices**

- [x] Caddy
- [x] Authentik
- [x] NetBird
- [x] Forgejo
  - [x] Forgejo Runner
- [x] Homarr
- [ ] Smallstep
- [ ] Syncthing
- [X] OpenWebui
  - [X] Olla
  - [X] Ollama
  - [X] Terminal
- [ ] Mail
- [ ] Jellyfin
- [ ] Immich

**Features part of each service**

- [ ] Auto update timer
- [x] Easy SSO setup with Authentik
- [ ] Easy secret generation and tracking


## Vision

My hope is to combine these files and my bootc images
([aidan-dubs/os-images](https://github.com/aidan-dubs/os-images))
into a home server OS that is open-source and using industry
standard technologies. My approach to thinking about this
project is "What if Redhat tasked engineers to make a
consumer ready home server OS?" 

Some general design principles I want to follow are:
- **Zero trust**. As much as possible should be identity aware
- **Multi-user first**. Honestly the focus on zero trust is more
  about convience than security. Onboarding and managing
  users should be easy and accessible. 
- **It shouldn't need a resident sysadmin**. Too many
  self-hosters treat self-hosting like a hobby because
  they're understandablely worried that if something
  happened to them, their family wouldn't be able to
  maintain the  self-hosted services or migrate off of them.
- **This project shouldn't create any unqiue or non standard
  ways of intereracting with standards tools**. Installing or
  creating custom services shouldn't require a specific
  format. A Quadlet Definition, Authentik blueprint, and
  Caddyfile should get most basic apps working. To further
  simplify this, generators from other standards to use.
  i.e. automating authentik and caddy entries based on the
  qudalet labels. 
